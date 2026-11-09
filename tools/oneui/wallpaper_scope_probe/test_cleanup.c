/* Runs real VFS failure paths in a new, private helper namespace only. */
#define main helper_operator_main
#include "helper.c"
#undef main
#include <sys/wait.h>

static void test_error(const char *s){perror(s);exit(3);}
static void test_path(char *b,const char *parent,const char *name){
 if(snprintf(b,PATH_MAX,"%s/%s",parent,name)>=PATH_MAX)test_error("test path");
}
int main(void){
 int identity_failures=0;
 for(int scenario=0;scenario<3;scenario++){
  pid_t child=fork();if(child<0)test_error("identity fork");
  if(!child){
   char pid[32];snprintf(pid,sizeof pid,"%d",getpid());
   if(scenario>=1 && setuid(1000))test_error("identity test UID");
   if(scenario==2){
    char expected[32],proc[PATH_MAX],raw[4096];unsigned long long start=process_start(pid);
    snprintf(proc,sizeof proc,"/proc/%s/stat",pid);int fd=open(proc,O_RDONLY);if(fd<0)test_error("positive identity stat");
    ssize_t n=read(fd,raw,sizeof raw-1);close(fd);if(n<=0)test_error("positive identity read");raw[n]=0;
    printf("observed_start=%llu raw_stat=%s",start,raw);fflush(stdout);
    snprintf(expected,sizeof expected,"%llu",start);process_identity(pid,expected,"1000");_exit(0);
   }
   process_identity(pid,"1","1000");_exit(4);
  }
  int status;if(waitpid(child,&status,0)<0)test_error("identity wait");
  int ok=WIFEXITED(status)&&WEXITSTATUS(status)==(scenario==2?0:2);
  printf("%s: exit=%d %s\n",scenario==0?"wrong-UID":scenario==1?"stale-starttime":"matching-identity",WIFEXITED(status)?WEXITSTATUS(status):-1,ok?"PASS":"FAIL");fflush(stdout);
  if(!ok)identity_failures++;
 }

 char before[128],after[128];ns(before);
 if(unshare(CLONE_NEWNS))test_error("test unshare");ns(after);
 if(!strcmp(before,after))test_error("test namespace did not change");
 if(mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL))test_error("test private namespace");
 char dir[PATH_MAX],view[PATH_MAX],fixture[PATH_MAX],bound[PATH_MAX],fifo[PATH_MAX];
 snprintf(dir,sizeof dir,"%s/test-cleanup-%d",root,getpid());
 if(mkdir(dir,0700))test_error("test directory");
 test_path(view,dir,"view");test_path(fixture,dir,"fixture");
 if(mkdir(view,0700)||mkdir(fixture,0700))test_error("test subdirectories");
 test_path(fifo,fixture,"unexpected-fifo");if(mkfifo(fifo,0600))test_error("test FIFO");
 struct stat original;if(stat("/system/lib64",&original))test_error("test original library view");
 int failures=0;
 for(int scenario=0;scenario<2;scenario++){
  pid_t child=fork();if(child<0)test_error("test fork");
  if(!child){
   if(mount("tmpfs",view,"tmpfs",MS_NOSUID|MS_NODEV,"size=1m"))test_error("test tmpfs");
   strcpy(active_mirror,view);mounted_mirror=1;
   test_path(bound,view,"retained.so");int fd=open(bound,O_CREAT|O_EXCL|O_WRONLY,0600);if(fd<0)test_error("test placeholder");close(fd);
   if(mount("/system/lib64/libobjectcapture.arcsoft.so",bound,NULL,MS_BIND,NULL))test_error("test nested original bind");
   if(mount(view,"/system/lib64",NULL,MS_BIND|MS_REC,NULL))test_error("test private recursive view");mounted_view=1;
   if(scenario==0){char huge[PATH_MAX+1],out[PATH_MAX];memset(huge,'x',PATH_MAX);huge[PATH_MAX]=0;path(out,huge,"overflow");}
   else mirror_tree(fixture,view,0);
   _exit(4);
  }
  int status;if(waitpid(child,&status,0)<0)test_error("test wait");
  int mounts=0;FILE *f=fopen("/proc/self/mountinfo","r");if(!f)test_error("test mountinfo");
  char *line=NULL;size_t capacity=0;while(getline(&line,&capacity,f)>=0)if(strstr(line,dir))mounts++;free(line);fclose(f);
  struct stat current;if(stat("/system/lib64",&current))test_error("test post-failure library view");
  int restored=original.st_dev==current.st_dev && original.st_ino==current.st_ino;
  int ok=WIFEXITED(status)&&WEXITSTATUS(status)==1&&mounts==0&&restored;
  printf("%s: exit=%d task_mounts=%d original_library_view=%s %s\n",scenario==0?"path-overflow":"unexpected-file-type",WIFEXITED(status)?WEXITSTATUS(status):-1,mounts,restored?"restored":"covered",ok?"PASS":"FAIL");fflush(stdout);
  if(!ok){failures++;if(!restored && umount2("/system/lib64",MNT_DETACH))test_error("test release leaked view");if(mounts && umount2(view,MNT_DETACH))test_error("test release leaked mirror");}
 }
 if(unlink(fifo)||rmdir(fixture)||rmdir(view)||rmdir(dir))test_error("test remove owned scratch");
 return (failures||identity_failures)?1:0;
}

#define _GNU_SOURCE
#include <sched.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/xattr.h>
#include <unistd.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>
#include <sys/wait.h>
static const char *root="/data/local/tmp/pam-object-scope-probe-20261109";
static int files,dirs,links,skipped;
static int mounted_mirror,mounted_view,created_mountpoint;
static char active_mirror[PATH_MAX];
static int rollback_owned(void){
 int failed=0;
 if(mounted_view){
  if(umount2("/system/lib64",MNT_DETACH)){perror("rollback library view");failed=1;}
  else mounted_view=0;
 }
 if(mounted_mirror){
  if(umount2(active_mirror,MNT_DETACH)){perror("rollback task mirror");failed=1;}
  else mounted_mirror=0;
 }
 if(created_mountpoint && !mounted_mirror){
  if(rmdir(active_mirror)){perror("remove owned empty mountpoint");failed=1;}
  else created_mountpoint=0;
 }
 return failed;
}
static _Noreturn void die(const char *s){
 perror(s);
 (void)rollback_owned();
 exit(1);
}
static void ns(char *b){ssize_t n=readlink("/proc/self/ns/mnt",b,127);if(n<0)die("readlink namespace");b[n]=0;}
static void path(char *b,const char *parent,const char *name){if(snprintf(b,PATH_MAX,"%s/%s",parent,name)>=PATH_MAX){errno=ENAMETOOLONG;die("path too long");}}
static void metadata(const char *src,const char *dst,const struct stat *s,int symlink){
 char label[1024]; ssize_t n=lgetxattr(src,"security.selinux",label,sizeof label);
 if(n<0)die("read original label");
 if(lsetxattr(dst,"security.selinux",label,n,0))die("label task mirror entry");
 if(lchown(dst,s->st_uid,s->st_gid))die("owner task mirror entry");
 if(!symlink && chmod(dst,s->st_mode&07777))die("mode task mirror directory");
 struct timespec t[2]={s->st_atim,s->st_mtim};
 if(utimensat(AT_FDCWD,dst,t,symlink?AT_SYMLINK_NOFOLLOW:0))die("times task mirror entry");
}
static void mirror_tree(const char *src,const char *dst,int top){
 struct stat ds;if(lstat(src,&ds))die("stat original directory");
 DIR *d=opendir(src);if(!d)die("open original directory");
 struct dirent *e;
 while((e=readdir(d))){
  if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
  if(top && !strcmp(e->d_name,"libobjectcapture_jni.arcsoft.so")){skipped++;continue;}
  char s[PATH_MAX],t[PATH_MAX];path(s,src,e->d_name);path(t,dst,e->d_name);
  struct stat st;if(lstat(s,&st))die("stat original entry");
  if(S_ISDIR(st.st_mode)){
   if(mkdir(t,0700))die("mkdir task mirror");dirs++;mirror_tree(s,t,0);
  }else if(S_ISLNK(st.st_mode)){
   char link[PATH_MAX];ssize_t n=readlink(s,link,sizeof link-1);if(n<0)die("read original symlink");link[n]=0;
   if(symlink(link,t))die("create task mirror symlink");metadata(s,t,&st,1);links++;
  }else if(S_ISREG(st.st_mode)){
   int fd=open(t,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)die("task mirror placeholder");close(fd);
   if(mount(s,t,NULL,MS_BIND,NULL))die("bind original regular file into task mirror");files++;
  }else{fprintf(stderr,"unexpected library entry type: %s\n",s);errno=EINVAL;die("unexpected library entry type");}
 }
 closedir(d);metadata(src,dst,&ds,0);
}

/* Linux stat field 22; comm may contain spaces and parentheses. */
static unsigned long long process_start(const char *pid){
 char proc[PATH_MAX],buffer[4096];snprintf(proc,sizeof proc,"/proc/%s/stat",pid);
 int fd=open(proc,O_RDONLY|O_CLOEXEC);if(fd<0)die("process starttime");
 ssize_t n=read(fd,buffer,sizeof buffer-1);close(fd);if(n<=0){errno=EINVAL;die("read process stat");}buffer[n]=0;
 char *last=strrchr(buffer,')');if(!last){errno=EINVAL;die("parse process stat");}
 char *save=NULL,*field=strtok_r(last+1," ", &save);
 for(int i=3;i<22 && field;i++)field=strtok_r(NULL," ",&save);
 if(!field){errno=EINVAL;die("missing process starttime");}
 char *end;unsigned long long value=strtoull(field,&end,10);
 if(!value||*end){errno=EINVAL;die("invalid process starttime");}return value;
}
static void process_identity(const char *pid,const char *expected_start,const char *expected_uid){
 char *end;unsigned long long start=strtoull(expected_start,&end,10);
 if(!*expected_start||*end||!start){fprintf(stderr,"invalid expected process starttime\n");exit(2);}
 unsigned long uid=strtoul(expected_uid,&end,10);
 if(!*expected_uid||*end||uid!=1000){fprintf(stderr,"expected DressRoom UID must be 1000\n");exit(2);}
 char proc[PATH_MAX];snprintf(proc,sizeof proc,"/proc/%s/status",pid);
 FILE *f=fopen(proc,"r");if(!f)die("process UID");
 char line[512];unsigned long real=0,effective=0,saved=0,fs=0;int found=0;
 while(fgets(line,sizeof line,f))if(sscanf(line,"Uid: %lu %lu %lu %lu",&real,&effective,&saved,&fs)==4){found=1;break;}fclose(f);
 if(!found||real!=uid||effective!=uid||saved!=uid||fs!=uid){fprintf(stderr,"DressRoom UID changed\n");exit(2);}
 if(process_start(pid)!=start){fprintf(stderr,"DressRoom process starttime changed\n");exit(2);}
}
static int target_namespace(const char *pid,const char *expected,const char *start,const char *uid){
 char *end;long n=strtol(pid,&end,10);
 if(*end || n<=1 || n>2147483647){fprintf(stderr,"target is not DressRoom\n");exit(2);}
 process_identity(pid,start,uid);
 char proc[PATH_MAX],cmd[128],nsname[128];
 snprintf(proc,sizeof proc,"/proc/%ld/cmdline",n);
 int f=open(proc,O_RDONLY);if(f<0){fprintf(stderr,"target is not DressRoom\n");exit(2);}
 ssize_t length=read(f,cmd,sizeof cmd-1);close(f);
 if(length<=0){fprintf(stderr,"target is not DressRoom\n");exit(2);}cmd[length]=0;
 if(strcmp(cmd,"com.samsung.android.app.dressroom")){fprintf(stderr,"target is not DressRoom\n");exit(2);}
 snprintf(proc,sizeof proc,"/proc/%ld/ns/mnt",n);
 length=readlink(proc,nsname,sizeof nsname-1);if(length<0)die("target namespace");nsname[length]=0;
 if(strcmp(nsname,expected)){fprintf(stderr,"target namespace changed\n");exit(2);}
 DIR *p=opendir("/proc");if(!p)die("process namespace inventory");
 struct dirent *e;int count=0;
 while((e=readdir(p))){
  char *tail;strtol(e->d_name,&tail,10);if(*tail || !*e->d_name)continue;
  char q[PATH_MAX],v[128];snprintf(q,sizeof q,"/proc/%s/ns/mnt",e->d_name);
  ssize_t z=readlink(q,v,sizeof v-1);if(z<0)continue;v[z]=0;
  if(!strcmp(v,expected) && strtol(e->d_name,NULL,10)!=getpid())count++;
 }
 closedir(p);
 if(count!=1){fprintf(stderr,"DressRoom namespace is not exclusive: %d members\n",count);exit(2);}
 f=open(proc,O_RDONLY|O_CLOEXEC);if(f<0)die("hold target namespace");
 process_identity(pid,start,uid);return f;
}
int main(int argc,char **argv){
 int app=argc==6 && (!strcmp(argv[1],"--apply") || !strcmp(argv[1],"--restore"));
 if(argc!=1 && !app){fprintf(stderr,"usage: helper [--apply|--restore DRESSROOM_PID EXPECTED_MOUNT_NAMESPACE EXPECTED_STARTTIME EXPECTED_UID]\n");return 2;}
 char before[128],after[128],mirror[PATH_MAX];ns(before);
 if(app){
  if(!strcmp(before,argv[3])){fprintf(stderr,"refuse caller/global namespace\n");return 2;}
  int fd=target_namespace(argv[2],argv[3],argv[4],argv[5]);
  if(setns(fd,CLONE_NEWNS))die("enter only verified exclusive DressRoom namespace");close(fd);
  ns(after);if(strcmp(after,argv[3]))die("verify selected namespace");
  int recheck=target_namespace(argv[2],argv[3],argv[4],argv[5]);close(recheck);
  if(snprintf(mirror,sizeof mirror,"%s/mirror-dressroom-%s",root,argv[2])>=PATH_MAX)return 2;
  if(!strcmp(argv[1],"--restore")){
   struct stat a,b;if(stat(mirror,&a) || stat("/system/lib64",&b))die("owned mirror identity");
   if(a.st_dev!=b.st_dev || a.st_ino!=b.st_ino){fprintf(stderr,"library view is not the owned task mirror\n");return 2;}
   strcpy(active_mirror,mirror);mounted_view=mounted_mirror=created_mountpoint=1;
   if(rollback_owned())return 1;
   printf("restored only DressRoom PID %s namespace %s\n",argv[2],after);return 0;
  }
  struct stat j;if(lstat("/system/lib64/libobjectcapture_jni.arcsoft.so",&j) || !S_ISREG(j.st_mode) || j.st_size!=240232){fprintf(stderr,"expected original JNI absent/changed; no duplicate trial\n");return 2;}
  if(mkdir(mirror,0755))die("create fresh owned mountpoint");
  strcpy(active_mirror,mirror);created_mountpoint=1;
 }else{
  if(unshare(CLONE_NEWNS))die("unshare helper only");ns(after);
  if(!strcmp(before,after)){fprintf(stderr,"namespace unchanged\n");return 1;}
  path(mirror,root,"mirror");
  if(mkdir(mirror,0755)){if(errno!=EEXIST)die("mkdir helper mountpoint");}
  else{strcpy(active_mirror,mirror);created_mountpoint=1;}
 }
 if(mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL))die("make selected isolated namespace private");
 if(mount("tmpfs",mirror,"tmpfs",MS_NOSUID|MS_NODEV,"size=16m,mode=0755"))die("mount namespace-only tmpfs");
 strcpy(active_mirror,mirror);mounted_mirror=1;
 mirror_tree("/system/lib64",mirror,1);
 if(skipped!=1){errno=EINVAL;die("expected exactly one omitted JNI entry");}
 if(mount(mirror,"/system/lib64",NULL,MS_BIND|MS_REC,NULL))die("rbind namespace-only library view");mounted_view=1;
 printf("%s namespace %s -> %s; original file binds=%d directories=%d symlinks=%d omitted=%d\n",app?"DressRoom":"helper",before,after,files,dirs,links,skipped);fflush(stdout);
 if(app)return 0;
 pid_t child=fork();if(child<0)die("fork helper verification");
 if(!child){
  execl("/system/bin/sh","sh","/data/local/tmp/pam-object-scope-probe-20261109/mirror-probe.sh",(char*)0);
  perror("exec helper verification");_exit(127);
 }
 int status;while(waitpid(child,&status,0)<0){if(errno!=EINTR)die("wait helper verification");}
 if(rollback_owned())return 1;
 return WIFEXITED(status)?WEXITSTATUS(status):1;
}

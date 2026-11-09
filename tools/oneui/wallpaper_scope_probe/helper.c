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
static const char *root="/data/local/tmp/pam-object-scope-probe-20261109";
static int files,dirs,links,skipped;
static int mounted_mirror,mounted_view;
static char active_mirror[PATH_MAX];
static void die(const char *s){
 perror(s);
 if(mounted_view && umount2("/system/lib64",MNT_DETACH))perror("rollback library view");
 if(mounted_mirror && umount2(active_mirror,MNT_DETACH))perror("rollback task mirror");
 exit(1);
}
static void ns(char *b){ssize_t n=readlink("/proc/self/ns/mnt",b,127);if(n<0)die("readlink namespace");b[n]=0;}
static void path(char *b,const char *parent,const char *name){if(snprintf(b,PATH_MAX,"%s/%s",parent,name)>=PATH_MAX){fprintf(stderr,"path too long\n");exit(1);}}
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
  }else{fprintf(stderr,"unexpected library entry type: %s\n",s);exit(1);}
 }
 closedir(d);metadata(src,dst,&ds,0);
}

static int target_namespace(const char *pid,const char *expected){
 char *end;long n=strtol(pid,&end,10);
 if(*end || n<=1 || n>2147483647){fprintf(stderr,"target is not DressRoom\n");exit(2);}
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
  if(!strcmp(v,expected))count++;
 }
 closedir(p);
 if(count!=1){fprintf(stderr,"DressRoom namespace is not exclusive: %d members\n",count);exit(2);}
 f=open(proc,O_RDONLY|O_CLOEXEC);if(f<0)die("hold target namespace");return f;
}
int main(int argc,char **argv){
 int app=argc==4 && (!strcmp(argv[1],"--apply") || !strcmp(argv[1],"--restore"));
 if(argc!=1 && !app){fprintf(stderr,"usage: helper [--apply|--restore DRESSROOM_PID EXPECTED_MOUNT_NAMESPACE]\n");return 2;}
 char before[128],after[128],mirror[PATH_MAX];ns(before);
 if(app){
  int fd=target_namespace(argv[2],argv[3]);
  if(setns(fd,CLONE_NEWNS))die("enter only verified exclusive DressRoom namespace");close(fd);
  ns(after);if(strcmp(after,argv[3]))die("verify selected namespace");
  if(snprintf(mirror,sizeof mirror,"%s/mirror-dressroom-%s",root,argv[2])>=PATH_MAX)return 2;
  if(!strcmp(argv[1],"--restore")){
   struct stat a,b;if(stat(mirror,&a) || stat("/system/lib64",&b))die("owned mirror identity");
   if(a.st_dev!=b.st_dev || a.st_ino!=b.st_ino){fprintf(stderr,"library view is not the owned task mirror\n");return 2;}
   if(umount2("/system/lib64",MNT_DETACH))die("restore original DressRoom library view");
   if(umount2(mirror,MNT_DETACH))die("detach owned task mirror");
   if(rmdir(mirror))die("remove owned empty mountpoint");
   printf("restored only DressRoom PID %s namespace %s\n",argv[2],after);return 0;
  }
  struct stat j;if(lstat("/system/lib64/libobjectcapture_jni.arcsoft.so",&j) || !S_ISREG(j.st_mode) || j.st_size!=240232){fprintf(stderr,"expected original JNI absent/changed; no duplicate trial\n");return 2;}
  if(mkdir(mirror,0755))die("create fresh owned mountpoint");
 }else{
  if(unshare(CLONE_NEWNS))die("unshare helper only");ns(after);
  if(!strcmp(before,after)){fprintf(stderr,"namespace unchanged\n");return 1;}
  path(mirror,root,"mirror");
  if(mkdir(mirror,0755) && errno!=EEXIST)die("mkdir helper mountpoint");
 }
 if(mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL))die("make selected isolated namespace private");
 if(mount("tmpfs",mirror,"tmpfs",MS_NOSUID|MS_NODEV,"size=16m,mode=0755"))die("mount namespace-only tmpfs");
 strcpy(active_mirror,mirror);mounted_mirror=1;
 mirror_tree("/system/lib64",mirror,1);
 if(skipped!=1)die("expected exactly one omitted JNI entry");
 if(mount(mirror,"/system/lib64",NULL,MS_BIND|MS_REC,NULL))die("rbind namespace-only library view");mounted_view=1;
 printf("%s namespace %s -> %s; original file binds=%d directories=%d symlinks=%d omitted=%d\n",app?"DressRoom":"helper",before,after,files,dirs,links,skipped);fflush(stdout);
 if(app)return 0;
 execl("/system/bin/sh","sh","/data/local/tmp/pam-object-scope-probe-20261109/mirror-probe.sh",(char*)0);
 die("exec helper verification");
}

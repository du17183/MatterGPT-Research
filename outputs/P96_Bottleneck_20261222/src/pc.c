/* Statistical attribution inside our own process. Only report shared-object offsets. */
#define _GNU_SOURCE
#include <signal.h>
#include <stdint.h>
#include <sys/time.h>
#include <dlfcn.h>
#include <ucontext.h>
static struct sigaction prev;
static uintptr_t ticks[150000];
static volatile sig_atomic_t n;
static void meter(int signum,siginfo_t *info,void*ctx){
 if(n<150000)ticks[n++]=((ucontext_t*)ctx)->uc_mcontext.gregs[REG_RIP];
}
int begin_sampling(void){
 struct sigaction s={0};
 sigemptyset(&s.sa_mask);s.sa_flags=SA_SIGINFO|SA_RESTART;s.sa_sigaction=meter;
 if(sigaction(SIGPROF,&s,&prev))return -1;
 n=0; struct itimerval it={{0,1000},{0,1000}};
 return setitimer(ITIMER_PROF,&it,0);
}
int finish_sampling(void){
 struct itimerval it={{0,0},{0,0}};
 setitimer(ITIMER_PROF,&it,0);sigaction(SIGPROF,&prev,0);
 return n;
}
const char *get_tick(int i,uintptr_t *offset){
 Dl_info d={0};if(!dladdr((void*)ticks[i],&d))return "unknown";
 *offset=ticks[i]-(uintptr_t)d.dli_fbase;return d.dli_fname;
}

#include <mach-o/dyld.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <stdio.h>
int main(int argc, char **argv) {
    char path[PATH_MAX], packages[PATH_MAX];
    uint32_t size = sizeof path;
    if (_NSGetExecutablePath(path,&size)) return 1;
    char *end=strrchr(path,'/');
    if (!end) return 1;
    *end=0;
    if (chdir(path)||chdir("../Resources")) return 1;
    if (!getcwd(packages,sizeof packages-10)) return 1;
    strcat(packages,"/packages");
    setenv("PYTHONPATH",packages,1);
    execl(PYTHON,"Phrase Recorder","-Bs","app.py",argc>1?argv[1]:NULL,(char *)NULL);
    return 1;
}

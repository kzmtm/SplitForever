// 32-bit Windows GUI entry point. Run the attached Python application without a shell.
typedef unsigned int U;
typedef unsigned short W;
#define WIN __attribute__((stdcall))
extern U WIN GetEnvironmentVariableW(const W*,W*,U);
extern U WIN GetModuleFileNameW(U,W*,U);
extern U WIN CreateProcessW(const W*,W*,void*,void*,U,U,void*,const W*,U*,U*);
extern U WIN WaitForSingleObject(U,U);
extern U WIN GetExitCodeProcess(U,U*);
extern U WIN CloseHandle(U);
extern void WIN ExitProcess(U);
extern U WIN MessageBoxW(U,const W*,const W*,U);
static W exe[600], self[4096], cmd[5000];
static W *add(W *p,const W *s){while(*s)*p++=*s++; *p=0;return p;}
static int run(const W *base,const W *tail){
    U n=GetEnvironmentVariableW(base,exe,500);
    if(!n || n>=500)return 0;
    add(exe+n,tail);
    W *p=add(add(cmd,L"\""),exe);
    add(add(add(p,L"\" -I -X utf8 \""),self),L"\"");
    U info[17]={68},proc[4],result=1;
    if(!CreateProcessW(exe,cmd,0,0,0,0x08000000,0,0,info,proc))return 0;
    CloseHandle(proc[1]);
    WaitForSingleObject(proc[0],0xffffffff);
    GetExitCodeProcess(proc[0],&result);
    CloseHandle(proc[0]);
    if(result)MessageBoxW(0,L"Setup could not complete. Check Python 3.12 and Tcl/Tk, or try Setup.cmd from the Windows ZIP for diagnostics.",L"SplitForever",16);
    ExitProcess(result);
    return 1;
}
void start(void){
    U n=GetModuleFileNameW(0,self,4096);
    if(n && n<4096){
        run(L"LOCALAPPDATA",L"\\Programs\\Python\\Python312\\python.exe");
        run(L"ProgramW6432",L"\\Python312\\python.exe");
        run(L"LOCALAPPDATA",L"\\Programs\\Python\\Python311\\python.exe");
        run(L"ProgramW6432",L"\\Python311\\python.exe");
    }
    MessageBoxW(0,L"Install 64-bit Python 3.12 with Tcl/Tk in its default location, then reopen setup.\n\nwinget install -e --id Python.Python.3.12\n\nFor custom Python paths, use Setup.cmd from the Windows ZIP.",L"SplitForever setup",48);
    ExitProcess(1);
}

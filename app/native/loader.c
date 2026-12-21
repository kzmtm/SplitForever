// Win32, freestanding. Only start the user's local SplitForever overlay.
typedef unsigned int U;
typedef unsigned short W;
#define WIN __attribute__((stdcall))
extern U WIN CreateThread(void*,U,U(WIN*)(void*),void*,U,U*);
extern U WIN CloseHandle(U);
extern U WIN GetEnvironmentVariableW(const W*,W*,U);
extern U WIN GetCurrentProcessId(void);
extern U WIN GetModuleFileNameW(U,W*,U);
extern U WIN CreateProcessW(const W*,W*,void*,void*,U,U,void*,const W*,U*,U*);
static W *append(W *p,const W *s){while(*s)*p++=*s++; *p=0;return p;}
static U WIN start(void *unused){
    (void)unused;
    W exe[512],home[384],cmd[960],digits[12];
    U n=GetModuleFileNameW(0,exe,512);
    if(n<13||n>=512)return 1;
    const W *target=L"tmforever.exe";
    for(U i=0;i<13;i++)if((exe[n-13+i]|32)!=target[i])return 1;
    n=GetEnvironmentVariableW(L"LOCALAPPDATA",home,320);
    if(!n||n>=320)return 2;
    append(home+n,L"\\SplitForever");
    append(append(exe,home),L"\\runtime\\Scripts\\pythonw.exe");
    W *p=append(append(append(append(cmd,L"\""),exe),L"\" -E -s \""),home);
    p=append(p,L"\\overlay.py\" ");
    U pid=GetCurrentProcessId(),k=0;
    do{digits[k++]=48+pid%10;pid/=10;}while(pid);
    while(k)*p++=digits[--k];
    *p=0;
    U info[17]={68},proc[4];
    if(!CreateProcessW(exe,cmd,0,0,0,0,0,home,info,proc))return 3;
    CloseHandle(proc[0]); CloseHandle(proc[1]); return 0;
}
U WIN DllMain(U module,U reason,void* reserved){
    (void)module;(void)reserved;
    if(reason==1){U h=CreateThread(0,0,start,0,0,0);if(h)CloseHandle(h);}
    return 1;
}

// Compatibility entry for loaders that import the first ordinal.
// DllMain remains the sole startup path.
void SplitForeverEntry(void) {}

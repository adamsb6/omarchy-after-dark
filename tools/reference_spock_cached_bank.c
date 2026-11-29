/* Read live original Spock Nomad cached DDBs. No module/controller writes. */
#include <windows.h>
#include <dos.h>
typedef void FAR *OBJ;
typedef OBJ (__cdecl FAR *PtrFn)(OBJ);
typedef DWORD (__cdecl FAR *LengthFn)(OBJ);
typedef void (__cdecl FAR *VoidFn)(OBJ);
typedef WORD (__cdecl FAR *WordFn)(OBJ);
static BYTE bits[32768];static DWORD row[256];static PALETTEENTRY palette[256];
static UINT timer;static WORD waited;static HMODULE mod,spock;static OBJ globals,canvas,wrapper,prop,bank;static WORD ds15;
static void log(WORD code,WORD a,WORD b,WORD c){WORD v[4];HFILE f=_lopen("C:\\NOMAD.LOG",OF_WRITE);if(f==HFILE_ERROR)f=_lcreat("C:\\NOMAD.LOG",0);if(f==HFILE_ERROR)return;_llseek(f,0,2);v[0]=code;v[1]=a;v[2]=b;v[3]=c;_lwrite(f,(LPCSTR)v,8);_lclose(f);}
static OBJ field(OBJ p,WORD at){return *(OBJ FAR*)((BYTE FAR*)p+at);}
static int locate(void){FARPROC proc;WORD cs,ds13;
 mod=GetModuleHandle("AD_MOD");spock=GetModuleHandle("SPOCK");if(!spock)spock=GetModuleHandle("SPOCK.AD");if(!mod||!spock)return 0;
 proc=GetProcAddress(spock,MAKEINTRESOURCE(4));if(!proc||*(BYTE FAR*)proc!=0xb8)return 0;ds15=*(WORD FAR*)((BYTE FAR*)proc+1);canvas=*(OBJ FAR*)MK_FP(ds15,0x170a);if(!canvas)return 0;
 proc=GetProcAddress(spock,MAKEINTRESOURCE(6));if(!proc||FP_OFF(proc)!=0x344c)return 0;cs=FP_SEG(proc);if(*(BYTE FAR*)MK_FP(cs,0x17a)!=0xb8)return 0;ds13=*(WORD FAR*)MK_FP(cs,0x17b);globals=MK_FP(ds13,0);
 wrapper=field(globals,0xc0);if(!wrapper)return 0;prop=field(wrapper,0xa);if(!prop||*(WORD FAR*)prop!=0x36f1||FP_SEG(field(prop,0))!=cs)return 0;bank=field(prop,0x68);if(!bank)return 0;return 1;
}
static int dump(void){PtrFn getPixels,access;VoidFn release;WordFn getDC;LengthFn length;OBJ frameHandle,frames,pixels,canvases[2];WORD metadata[12],k,x,y,header[12];DWORD before,after,n,bytes;HFILE f;HDC screen,dc;HBITMAP bitmap;BITMAP b;COLORREF c;OBJ afterWrapper;
 getPixels=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(430));getDC=(WordFn)GetProcAddress(mod,MAKEINTRESOURCE(350));access=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(272));release=(VoidFn)GetProcAddress(mod,MAKEINTRESOURCE(270));length=(LengthFn)GetProcAddress(mod,MAKEINTRESOURCE(263));
 f=_lcreat("C:\\NOMAD.BIN",0);if(f==HFILE_ERROR)return 0;_lwrite(f,"NOMADB01",8);before=*(DWORD FAR*)MK_FP(ds15,0x14f2);metadata[0]=FP_SEG(globals);metadata[1]=FP_OFF(wrapper);metadata[2]=FP_SEG(wrapper);metadata[3]=FP_OFF(prop);metadata[4]=FP_SEG(prop);metadata[5]=FP_OFF(bank);metadata[6]=FP_SEG(bank);metadata[7]=*(WORD FAR*)((BYTE FAR*)globals+0x7a);metadata[8]=*(WORD FAR*)((BYTE FAR*)bank+0x10);metadata[9]=FP_SEG(canvas);metadata[10]=0;metadata[11]=0;_lwrite(f,(LPCSTR)metadata,sizeof(metadata));_lwrite(f,(LPCSTR)&before,4);_lwrite(f,(LPCSTR)bank,34);_lwrite(f,(LPCSTR)prop,162);
 frameHandle=field(bank,0xc);bytes=length(frameHandle);if(bytes>8192){_lclose(f);return 0;}frames=access(frameHandle);_lwrite(f,(LPCSTR)&bytes,4);_lwrite(f,(LPCSTR)frames,(WORD)bytes);release(frameHandle);
 screen=GetDC(NULL);if(GetSystemPaletteEntries(screen,0,256,palette)!=256){_lclose(f);return 0;}_lwrite(f,(LPCSTR)palette,sizeof(palette));ReleaseDC(NULL,screen);
 canvases[0]=field(bank,4);canvases[1]=field(bank,8);
 for(k=0;k<2;k++){
  pixels=getPixels(canvases[k]);bitmap=*(HBITMAP FAR*)((BYTE FAR*)pixels+0x2e);if(GetObject(bitmap,sizeof(b),&b)!=sizeof(b)||b.bmWidth>256||b.bmHeight>512||b.bmWidth<1||b.bmHeight<1){_lclose(f);return 0;}
  n=(DWORD)b.bmWidthBytes*b.bmHeight;if(n>sizeof(bits)||GetBitmapBits(bitmap,n,bits)!=n){_lclose(f);return 0;}dc=(HDC)getDC(pixels);header[0]=k;header[1]=b.bmWidth;header[2]=b.bmHeight;header[3]=b.bmWidthBytes;header[4]=b.bmPlanes;header[5]=b.bmBitsPixel;header[6]=(WORD)n;header[7]=(WORD)(n>>16);header[8]=(WORD)bitmap;header[9]=GetStretchBltMode(dc);header[10]=FP_OFF(pixels);header[11]=FP_SEG(pixels);_lwrite(f,(LPCSTR)header,sizeof(header));_lwrite(f,(LPCSTR)bits,(WORD)n);
  for(y=0;y<b.bmHeight;y++){for(x=0;x<b.bmWidth;x++){c=GetPixel(dc,x,y);if(c==0xffffffffUL){_lclose(f);return 0;}row[x]=c;}_lwrite(f,(LPCSTR)row,b.bmWidth*4);}log(200,k,b.bmWidth,b.bmHeight);
 }
 after=*(DWORD FAR*)MK_FP(ds15,0x14f2);afterWrapper=field(globals,0xc0);_lwrite(f,(LPCSTR)&after,4);_lwrite(f,(LPCSTR)&afterWrapper,4);_lwrite(f,before==after&&wrapper==afterWrapper?"COMPLETE":"CHANGED!",8);_lclose(f);return before==after&&wrapper==afterWrapper;
}
static void FAR PASCAL tick(HWND w,UINT m,UINT id,DWORD t){if(!locate()){waited++;if(waited%20==0)log(1,waited,(WORD)mod,(WORD)spock);return;}log(100,FP_SEG(wrapper),FP_SEG(prop),FP_SEG(bank));log(dump()?400:999,0,0,0);KillTimer(NULL,timer);PostQuitMessage(0);}
int PASCAL WinMain(HINSTANCE current,HINSTANCE previous,LPSTR command,int show){MSG msg;FARPROC callback;log(0,0,0,0);callback=MakeProcInstance((FARPROC)tick,current);timer=SetTimer(NULL,1,500,(TIMERPROC)callback);if(!timer)return 1;while(GetMessage(&msg,NULL,0,0)){TranslateMessage(&msg);DispatchMessage(&msg);}FreeProcInstance(callback);return msg.wParam;}

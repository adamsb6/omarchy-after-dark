/* Read-only original SPACE.AD cache qualification for Windows3.11.
 * Build with OpenWatcom16: wcl -bt=windows -ml -l=windows -fe=borgbnk3.exe reference_space_borg.c
 * Run from read-only floppy alongside the original module; start Space Demo.
 * Writes only C:\BORG3.LOG/BIN and C:\BORGRO3.BIN. No original pixels/state are patched.
 * Readback proves original cached DDB bits against every GetPixel, then measures
 * nine offscreen SRCAND/SRCPAINT cases with explicit black text/white background.
 * Source/profile guard and parsing: qualify_space_borg.py. Private outputs stay
 * outside the repo. This is not a whole-module framebuffer or cadence assay.
 */
/* Read live original Space Borg cached DDBs. No module/controller writes. */
#include <windows.h>
#include <dos.h>
typedef void FAR *OBJ;
typedef OBJ (__cdecl FAR *PtrFn)(OBJ);
typedef DWORD (__cdecl FAR *LengthFn)(OBJ);
typedef void (__cdecl FAR *VoidFn)(OBJ);
typedef WORD (__cdecl FAR *WordFn)(OBJ);
static BYTE bits[32768];static DWORD row[256];static PALETTEENTRY palette[256];
static UINT timer;static WORD waited;static HMODULE mod,space;static OBJ globals,canvas,wrapper,prop,bank;static WORD ds15;
static void log(WORD code,WORD a,WORD b,WORD c){WORD v[4];HFILE f=_lopen("C:\\BORG3.LOG",OF_WRITE);if(f==HFILE_ERROR)f=_lcreat("C:\\BORG3.LOG",0);if(f==HFILE_ERROR)return;_llseek(f,0,2);v[0]=code;v[1]=a;v[2]=b;v[3]=c;_lwrite(f,(LPCSTR)v,8);_lclose(f);}
static OBJ field(OBJ p,WORD at){return *(OBJ FAR*)((BYTE FAR*)p+at);}
static int locate(void){FARPROC proc;OBJ FAR *current;OBJ vtable;WORD i;
 mod=GetModuleHandle("AD_MOD");space=GetModuleHandle("SPACE");if(!space)space=GetModuleHandle("SPACE.AD");if(!mod||!space)return 0;
 proc=GetProcAddress(space,MAKEINTRESOURCE(11));if(!proc||*(BYTE FAR*)proc!=0xb8)return 0;ds15=*(WORD FAR*)((BYTE FAR*)proc+1);
 current=(OBJ FAR*)GetProcAddress(mod,MAKEINTRESOURCE(91));if(!current||!*current)return 0;globals=*current;vtable=field(globals,0);
 if(waited%20==0)log(10,FP_OFF(vtable),FP_SEG(vtable),FP_SEG(proc));if(FP_OFF(vtable)!=0x1614)return 0;
 canvas=field(globals,0x16);if(!canvas)return 0;prop=NULL;
 for(i=0;i<14;i++){wrapper=field(globals,0x3c+i*4);if(!wrapper)continue;vtable=field(wrapper,0);if(FP_OFF(vtable)==0x565&&*(WORD FAR*)((BYTE FAR*)wrapper+0x70)==11&&*(WORD FAR*)((BYTE FAR*)wrapper+0x72)==30){prop=wrapper;break;}}
 if(waited%20==0)log(11,FP_OFF(prop),FP_SEG(prop),prop?*(WORD FAR*)((BYTE FAR*)prop+0x6c):0);if(!prop||!*(WORD FAR*)((BYTE FAR*)prop+0x6c))return 0;bank=field(prop,0x74);if(!bank||*(WORD FAR*)((BYTE FAR*)bank+0x10)!=3||!field(bank,4)||!field(bank,8))return 0;return 1;
}
static int dump(void){PtrFn getPixels,access;VoidFn release;WordFn getDC;LengthFn length;OBJ frameHandle,frames,pixels,canvases[2];WORD metadata[12],k,x,y,header[12];DWORD before,after,n,bytes;HFILE f;HDC screen,dc;HBITMAP bitmap;BITMAP b;COLORREF c;OBJ afterWrapper;
 getPixels=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(430));getDC=(WordFn)GetProcAddress(mod,MAKEINTRESOURCE(350));access=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(272));release=(VoidFn)GetProcAddress(mod,MAKEINTRESOURCE(270));length=(LengthFn)GetProcAddress(mod,MAKEINTRESOURCE(263));
 f=_lcreat("C:\\BORG3.BIN",0);if(f==HFILE_ERROR)return 0;_lwrite(f,"BORGB001",8);before=*(DWORD FAR*)MK_FP(ds15,0x544);metadata[0]=FP_SEG(globals);metadata[1]=FP_OFF(wrapper);metadata[2]=FP_SEG(wrapper);metadata[3]=FP_OFF(prop);metadata[4]=FP_SEG(prop);metadata[5]=FP_OFF(bank);metadata[6]=FP_SEG(bank);metadata[7]=*(WORD FAR*)((BYTE FAR*)prop+0x80);metadata[8]=*(WORD FAR*)((BYTE FAR*)bank+0x10);metadata[9]=FP_SEG(canvas);metadata[10]=0;metadata[11]=0;_lwrite(f,(LPCSTR)metadata,sizeof(metadata));_lwrite(f,(LPCSTR)&before,4);_lwrite(f,(LPCSTR)bank,32);_lwrite(f,(LPCSTR)prop,130);_lwrite(f,(LPCSTR)globals,120);
 frameHandle=field(bank,0xc);bytes=length(frameHandle);if(bytes>8192){_lclose(f);return 0;}frames=access(frameHandle);_lwrite(f,(LPCSTR)&bytes,4);_lwrite(f,(LPCSTR)frames,(WORD)bytes);release(frameHandle);
 screen=GetDC(NULL);if(GetSystemPaletteEntries(screen,0,256,palette)!=256){_lclose(f);return 0;}_lwrite(f,(LPCSTR)palette,sizeof(palette));ReleaseDC(NULL,screen);
 canvases[0]=field(bank,4);canvases[1]=field(bank,8);
 for(k=0;k<2;k++){
  pixels=getPixels(canvases[k]);bitmap=*(HBITMAP FAR*)((BYTE FAR*)pixels+0x2e);if(GetObject(bitmap,sizeof(b),&b)!=sizeof(b)||b.bmWidth>256||b.bmHeight>512||b.bmWidth<1||b.bmHeight<1){_lclose(f);return 0;}
  n=(DWORD)b.bmWidthBytes*b.bmHeight;if(n>sizeof(bits)||GetBitmapBits(bitmap,n,bits)!=n){_lclose(f);return 0;}dc=(HDC)getDC(pixels);header[0]=k;header[1]=b.bmWidth;header[2]=b.bmHeight;header[3]=b.bmWidthBytes;header[4]=b.bmPlanes;header[5]=b.bmBitsPixel;header[6]=(WORD)n;header[7]=(WORD)(n>>16);header[8]=(WORD)bitmap;header[9]=GetStretchBltMode(dc);header[10]=FP_OFF(pixels);header[11]=FP_SEG(pixels);_lwrite(f,(LPCSTR)header,sizeof(header));_lwrite(f,(LPCSTR)bits,(WORD)n);
  for(y=0;y<b.bmHeight;y++){for(x=0;x<b.bmWidth;x++){c=GetPixel(dc,x,y);if(c==0xffffffffUL){_lclose(f);return 0;}row[x]=c;}_lwrite(f,(LPCSTR)row,b.bmWidth*4);}log(200,k,b.bmWidth,b.bmHeight);
 }
 after=*(DWORD FAR*)MK_FP(ds15,0x544);afterWrapper=prop;_lwrite(f,(LPCSTR)&after,4);_lwrite(f,(LPCSTR)&afterWrapper,4);_lwrite(f,before==after&&wrapper==afterWrapper?"COMPLETE":"CHANGED!",8);_lclose(f);return before==after&&wrapper==afterWrapper;
}
static int composites(void){PtrFn getPixels,access;VoidFn release;WordFn getDC;typedef HPALETTE(__cdecl FAR *MapFn)(OBJ);MapFn map;OBJ frames,pixels,handle;HDC screen,dc,colour,mask;HPALETTE pal,oldPal;HBITMAP bitmap,old;BITMAP b;RECT frame;HFILE f;WORD i,k,x,y,backgrounds[3]={0,37,255},header[8];DWORD n,c,before,after;
 getPixels=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(430));getDC=(WordFn)GetProcAddress(mod,MAKEINTRESOURCE(350));access=(PtrFn)GetProcAddress(mod,MAKEINTRESOURCE(272));release=(VoidFn)GetProcAddress(mod,MAKEINTRESOURCE(270));map=(MapFn)GetProcAddress(mod,MAKEINTRESOURCE(366));before=*(DWORD FAR*)MK_FP(ds15,0x544);
 pixels=getPixels(field(bank,4));colour=(HDC)getDC(pixels);pixels=getPixels(field(bank,8));mask=(HDC)getDC(pixels);pal=map(canvas);if(!colour||!mask||!pal)return 0;screen=GetDC(NULL);dc=CreateCompatibleDC(screen);oldPal=SelectPalette(dc,pal,FALSE);SetTextColor(dc,RGB(0,0,0));SetBkColor(dc,RGB(255,255,255));f=_lcreat("C:\\BORGRO3.BIN",0);if(f==HFILE_ERROR)return 0;_lwrite(f,"BORGROP1",8);GetSystemPaletteEntries(screen,0,256,palette);_lwrite(f,(LPCSTR)palette,sizeof(palette));handle=field(bank,0xc);frames=access(handle);
 for(i=0;i<3;i++){frame=*((RECT FAR*)((BYTE FAR*)frames+8*i));for(k=0;k<3;k++){
  bitmap=CreateBitmap(frame.right-frame.left,frame.bottom-frame.top,1,8,NULL);if(!bitmap)return 0;old=SelectObject(dc,bitmap);if(GetObject(bitmap,sizeof(b),&b)!=sizeof(b))return 0;n=(DWORD)b.bmWidthBytes*b.bmHeight;if(n>sizeof(bits))return 0;for(x=0;x<(WORD)n;x++)bits[x]=(BYTE)backgrounds[k];if(SetBitmapBits(bitmap,n,bits)!=n)return 0;
  if(!BitBlt(dc,0,0,b.bmWidth,b.bmHeight,mask,frame.left,frame.top,SRCAND)||!BitBlt(dc,0,0,b.bmWidth,b.bmHeight,colour,frame.left,frame.top,SRCPAINT))return 0;
  if(GetBitmapBits(bitmap,n,bits)!=n)return 0;header[0]=i;header[1]=backgrounds[k];header[2]=b.bmWidth;header[3]=b.bmHeight;header[4]=b.bmWidthBytes;header[5]=b.bmBitsPixel;header[6]=(WORD)n;header[7]=(WORD)(n>>16);_lwrite(f,(LPCSTR)header,sizeof(header));_lwrite(f,(LPCSTR)bits,(WORD)n);
  for(y=0;y<b.bmHeight;y++){for(x=0;x<b.bmWidth;x++){c=GetPixel(dc,x,y);if(c==0xffffffffUL)return 0;row[x]=c;}_lwrite(f,(LPCSTR)row,b.bmWidth*4);}SelectObject(dc,old);DeleteObject(bitmap);log(300,i,k,0);
 }}release(handle);GetSystemPaletteEntries(screen,0,256,palette);_lwrite(f,(LPCSTR)palette,sizeof(palette));after=*(DWORD FAR*)MK_FP(ds15,0x544);_lwrite(f,(LPCSTR)&before,4);_lwrite(f,(LPCSTR)&after,4);_lwrite(f,before==after?"COMPLETE":"CHANGED!",8);_lclose(f);SelectPalette(dc,oldPal,FALSE);DeleteDC(dc);ReleaseDC(NULL,screen);return before==after;
}
static void FAR PASCAL tick(HWND w,UINT m,UINT id,DWORD t){if(!locate()){waited++;if(waited%20==0)log(1,waited,(WORD)mod,(WORD)space);return;}log(100,FP_SEG(wrapper),FP_SEG(prop),FP_SEG(bank));log(dump()&&composites()?400:999,0,0,0);KillTimer(NULL,timer);PostQuitMessage(0);}
int PASCAL WinMain(HINSTANCE current,HINSTANCE previous,LPSTR command,int show){MSG msg;FARPROC callback;log(0,0,0,0);callback=MakeProcInstance((FARPROC)tick,current);timer=SetTimer(NULL,1,500,(TIMERPROC)callback);if(!timer)return 1;while(GetMessage(&msg,NULL,0,0)){TranslateMessage(&msg);DispatchMessage(&msg);}FreeProcInstance(callback);return msg.wParam;}

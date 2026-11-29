/* Read-only original Spock runtime palette probe. No palette selection,
   realization, source patch or GDI drawing. */
#include <windows.h>
#include <dos.h>
#include <conio.h>
static BYTE dac[768];
typedef void FAR *OBJ;
typedef struct {WORD r,g,b;} XRGB;
typedef WORD (__cdecl FAR *SizeFn)(OBJ);
typedef WORD (__cdecl FAR *NearFn)(OBJ,XRGB FAR*);
typedef void (__cdecl FAR *ColorFn)(OBJ,XRGB FAR*,DWORD FAR*);
typedef void (__cdecl FAR *IndexFn)(OBJ,DWORD,XRGB FAR*);
typedef WORD (__cdecl FAR *DepthFn)(OBJ);
typedef HPALETTE (__cdecl FAR *MapFn)(OBJ);
static PALETTEENTRY systemPal[256],logicalPal[256];
static WORD input[7000];static XRGB xp[256];
static DWORD grid[1280],canonical[768];
static WORD warmup;static UINT timer;static WORD samples,plane=59,waiting;
static HMODULE mod,spock;static OBJ canvas,xpalette,cached;static HPALETTE hpal,hmap;
static SizeFn sizeFn;static NearFn nearFn;static ColorFn colorFn;static IndexFn indexFn;static DepthFn depthFn;static MapFn mapFn;
static void log(WORD code,WORD a,WORD b,WORD c){WORD w[4];HFILE f=_lopen("C:\\SP3LOG.BIN",OF_WRITE);if(f==HFILE_ERROR)f=_lcreat("C:\\SP3LOG.BIN",0);if(f==HFILE_ERROR)return;_llseek(f,0,2);w[0]=code;w[1]=a;w[2]=b;w[3]=c;_lwrite(f,(LPCSTR)w,8);_lclose(f);}
static OBJ pointer(WORD ordinal){OBJ FAR *p=(OBJ FAR*)GetProcAddress(mod,MAKEINTRESOURCE(ordinal));return p?*p:NULL;}
static WORD word(WORD ordinal){WORD FAR *p=(WORD FAR*)GetProcAddress(mod,MAKEINTRESOURCE(ordinal));return p?*p:0;}
static int locate(void){FARPROC draw;BYTE FAR *code;WORD ds;
 mod=GetModuleHandle("AD_MOD");spock=GetModuleHandle("SPOCK");if(!spock)spock=GetModuleHandle("SPOCK.AD");if(!mod||!spock)return 0;
 draw=GetProcAddress(spock,MAKEINTRESOURCE(4));if(!draw)return 0;code=(BYTE FAR*)draw;if(code[0]!=0xb8)return 0;ds=*(WORD FAR*)(code+1);
 canvas=*(OBJ FAR*)MK_FP(ds,0x170a);if(!canvas)return 0;xpalette=pointer(360);if(!xpalette)return 0;cached=pointer(77);
 sizeFn=(SizeFn)GetProcAddress(mod,MAKEINTRESOURCE(328));nearFn=(NearFn)GetProcAddress(mod,MAKEINTRESOURCE(323));colorFn=(ColorFn)GetProcAddress(mod,MAKEINTRESOURCE(379));indexFn=(IndexFn)GetProcAddress(mod,MAKEINTRESOURCE(378));depthFn=(DepthFn)GetProcAddress(mod,MAKEINTRESOURCE(431));mapFn=(MapFn)GetProcAddress(mod,MAKEINTRESOURCE(366));
 if(!sizeFn||!nearFn||!colorFn||!indexFn||!depthFn||!mapFn)return 0;if(depthFn(canvas)!=8)return 0;hpal=(HPALETTE)word(359);hmap=mapFn(canvas);return hpal&&hmap;
}
static int capture(void){HFILE f,in;HDC dc;WORD n,i,sysn,paln,mapn,h[24];XRGB c,back;DWORD idx;WORD record[13];HMODULE resource;typedef WORD (__cdecl FAR *ReadFn)(void);ReadFn getMaster,getPremap;
 dc=GetDC(NULL);sysn=GetSystemPaletteEntries(dc,0,256,systemPal);if(sysn!=256){ReleaseDC(NULL,dc);return 0;}log(100,sysn,(WORD)hpal,(WORD)hmap);
 {HFILE df=_lcreat("C:\\SP3DAC.BIN",0);WORD j;outp(0x3c7,0);for(j=0;j<768;j++)dac[j]=(BYTE)inp(0x3c9);if(df!=HFILE_ERROR){_lwrite(df,(LPCSTR)dac,768);_lclose(df);}}
 f=_lcreat("C:\\SP3PAL.BIN",0);if(f==HFILE_ERROR){ReleaseDC(NULL,dc);return 0;}_lwrite(f,"SP3PAL01",8);n=sizeFn(xpalette);if(n>256){_lclose(f);ReleaseDC(NULL,dc);return 0;}
 h[0]=n;h[1]=GetDeviceCaps(dc,BITSPIXEL);h[2]=GetDeviceCaps(dc,PLANES);h[3]=GetDeviceCaps(dc,SIZEPALETTE);h[4]=GetDeviceCaps(dc,NUMRESERVED);h[5]=(WORD)hpal;h[6]=(WORD)hmap;h[7]=word(357);h[8]=FP_OFF(canvas);h[9]=FP_SEG(canvas);h[10]=FP_OFF(xpalette);h[11]=FP_SEG(xpalette);h[12]=FP_OFF(cached);h[13]=FP_SEG(cached);h[14]=(WORD)spock;h[15]=(WORD)mod;
 resource=GetModuleHandle("AD_RSRC");getMaster=resource?(ReadFn)GetProcAddress(resource,MAKEINTRESOURCE(138)):NULL;getPremap=resource?(ReadFn)GetProcAddress(resource,MAKEINTRESOURCE(8)):NULL;h[16]=getMaster?getMaster():0;h[17]=getPremap?getPremap():0;h[18]=word(370);h[19]=word(362);h[20]=word(361);h[21]=word(363);h[22]=word(364);h[23]=0;
 _lwrite(f,(LPCSTR)h,sizeof(h));_lwrite(f,(LPCSTR)systemPal,sizeof(systemPal));
 for(i=0;i<n;i++){XRGB FAR *p=(XRGB FAR*)((BYTE FAR*)xpalette+10+6*i);xp[i]=*p;}_lwrite(f,(LPCSTR)xp,n*sizeof(XRGB));paln=GetPaletteEntries(hpal,0,256,logicalPal);_lwrite(f,(LPCSTR)&paln,2);_lwrite(f,(LPCSTR)logicalPal,paln*4);mapn=GetPaletteEntries(hmap,0,256,logicalPal);_lwrite(f,(LPCSTR)&mapn,2);_lwrite(f,(LPCSTR)logicalPal,mapn*4);
 in=_lopen("A:\\COLORS.BIN",OF_READ);if(in==HFILE_ERROR){_lclose(f);ReleaseDC(NULL,dc);return 0;}_lread(in,(LPSTR)&samples,2);if(samples>2300){_lclose(in);_lclose(f);ReleaseDC(NULL,dc);return 0;}_lread(in,(LPSTR)input,samples*6);_lclose(in);_lwrite(f,(LPCSTR)&samples,2);
 for(i=0;i<samples;i++){c.r=input[i*3];c.g=input[i*3+1];c.b=input[i*3+2];idx=0xdeadbeefUL;colorFn(canvas,&c,&idx);indexFn(canvas,idx,&back);record[0]=c.r;record[1]=c.g;record[2]=c.b;record[3]=nearFn(xpalette,&c);record[4]=GetNearestPaletteIndex(hmap,RGB(c.r>>8,c.g>>8,c.b>>8));record[5]=(WORD)idx;record[6]=(WORD)(idx>>16);record[7]=back.r;record[8]=back.g;record[9]=back.b;idx=GetNearestColor(dc,RGB(c.r>>8,c.g>>8,c.b>>8));record[10]=(WORD)idx;record[11]=(WORD)(idx>>16);record[12]=0;_lwrite(f,(LPCSTR)record,sizeof(record));}
 for(i=0;i<256;i++){indexFn(canvas,(DWORD)i,&back);canonical[3*i]=back.r;canonical[3*i+1]=back.g;canonical[3*i+2]=back.b;}_lwrite(f,(LPCSTR)canonical,sizeof(canonical));_lwrite(f,"COMPLETE",8);_lclose(f);ReleaseDC(NULL,dc);log(200,n,samples,h[16]);return 1;
}
static void FAR PASCAL tick(HWND window,UINT message,UINT ident,DWORD time){WORD g,b,k;XRGB rgb;HFILE f;DWORD idx;
 if(++warmup<30)return;
 if(!locate()){waiting++;if(waiting%10==0)log(1,waiting,(WORD)mod,(WORD)spock);return;}
 if(!samples){if(!capture()){log(999,0,0,0);KillTimer(NULL,timer);PostQuitMessage(2);}return;}
 if(plane<59){k=0;rgb.r=plane<<8;for(g=0;g<32;g++)for(b=0;b<40;b++){rgb.g=g<<8;rgb.b=b<<8;idx=0xdeadbeefUL;colorFn(canvas,&rgb,&idx);grid[k++]=idx;}f=_lopen("C:\\SP3GRID.BIN",OF_WRITE);if(f==HFILE_ERROR)f=_lcreat("C:\\SP3GRID.BIN",0);if(f==HFILE_ERROR){log(998,plane,0,0);return;}_llseek(f,0,2);_lwrite(f,(LPCSTR)&plane,2);_lwrite(f,(LPCSTR)grid,sizeof(grid));_lclose(f);log(300,plane,k,0);plane++;return;}
 log(400,plane,0,0);KillTimer(NULL,timer);PostQuitMessage(0);
}
int PASCAL WinMain(HINSTANCE current,HINSTANCE previous,LPSTR command,int show){MSG msg;FARPROC callback;log(0,0,0,0);callback=MakeProcInstance((FARPROC)tick,current);timer=SetTimer(NULL,1,500,(TIMERPROC)callback);if(!timer)return 1;while(GetMessage(&msg,NULL,0,0)){TranslateMessage(&msg);DispatchMessage(&msg);}FreeProcInstance(callback);return msg.wParam;}

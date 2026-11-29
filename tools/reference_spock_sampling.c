/* Reference-only Win16 assay. Read-only A: DIB inputs; output C:\FLW6.*. */
#include <windows.h>
static BYTE inputBits[16384],pixels[40000],paletteBits[2048];
static struct{BITMAPINFOHEADER h;RGBQUAD colours[256];} result;
static WORD sizes[4][8][2]={{{2,4},{8,12},{14,20},{20,28},{26,36},{32,44},{38,52},{44,60}},{{100,48}},{{96,48}},{{98,48}}};
static WORD sources[4][2]={{44,60},{50,24},{46,24},{48,24}};
static HFILE logFile;static HDC deviceScreen;static HPALETTE activePalette=NULL;
static void stage(WORD actor,WORD mask,WORD raw,WORD memory,WORD frame,WORD call){WORD r[6];HFILE f;r[0]=actor;r[1]=mask;r[2]=raw;r[3]=memory;r[4]=frame;r[5]=call;f=_lopen("C:\\FLW6.LOG",OF_WRITE);_llseek(f,0,2);_lwrite(f,(LPCSTR)r,sizeof(r));_lclose(f);}
static PALETTEENTRY systemColours[256];
static int save(HFILE out,HDC dc,HBITMAP bitmap,WORD actor,WORD mask,WORD raw,WORD memory,WORD frame,WORD w,WORD h){WORD header[12],point[2];BITMAP info;DWORD length;LONG got;int x,y,i,j;COLORREF color;
 stage(actor,mask,raw,memory,frame,400);if(GetObject(bitmap,sizeof(info),&info)!=sizeof(info))return 0;length=(DWORD)info.bmWidthBytes*h;if(length>sizeof(pixels))return 0;
 got=GetBitmapBits(bitmap,length,pixels);stage(actor,mask,raw,memory,frame,401);if(got!=length)return 0;
 if(mask&&info.bmBitsPixel==1){for(i=0;i<256;i++){systemColours[i].peRed=0;systemColours[i].peGreen=0;systemColours[i].peBlue=0;systemColours[i].peFlags=0;}systemColours[1].peRed=255;systemColours[1].peGreen=255;systemColours[1].peBlue=255;}
 else{stage(actor,mask,raw,memory,frame,402);if(GetSystemPaletteEntries(deviceScreen,0,256,systemColours)!=256)return 0;stage(actor,mask,raw,memory,frame,403);}
 header[0]=actor;header[1]=mask;header[2]=raw;header[3]=memory;header[4]=frame;header[5]=w;header[6]=h;header[7]=info.bmBitsPixel;header[8]=info.bmWidthBytes;header[9]=(WORD)length;header[10]=(WORD)(length>>16);header[11]=16+(raw==2?w*h:(raw?h:w));_lwrite(out,(LPCSTR)header,sizeof(header));_lwrite(out,(LPCSTR)systemColours,sizeof(systemColours));_lwrite(out,(LPCSTR)pixels,(WORD)length);
 for(j=0;j<4;j++){y=j*(h-1)/3;stage(actor,mask,raw,memory,frame,500+j);for(i=0;i<4;i++){x=i*(w-1)/3;point[0]=x;point[1]=y;color=GetPixel(dc,x,y);if(color==0xffffffffL)return 0;_lwrite(out,(LPCSTR)point,sizeof(point));_lwrite(out,(LPCSTR)&color,sizeof(color));}}
 for(j=0;j<(raw==2?w*h:(raw?h:w));j++){
  x=raw==2?j%w:(raw?0:j);y=raw==2?j/w:(raw?j:0);point[0]=x;point[1]=y;color=GetPixel(dc,x,y);if(color==0xffffffffL)return 0;_lwrite(out,(LPCSTR)point,sizeof(point));_lwrite(out,(LPCSTR)&color,sizeof(color));
 }
 stage(actor,mask,raw,memory,frame,508);return 1;}

static struct{BITMAPINFOHEADER h;RGBQUAD colours[16];} codeDib;
static struct{WORD version,count;PALETTEENTRY colours[16];} codePalette;
int PASCAL WinMain(HINSTANCE current,HINSTANCE previous,LPSTR command,int show){
 HDC screen,source,destination;HBITMAP backing=NULL,target=NULL,oldSource=NULL,oldDestination=NULL;
 HPALETTE palette=NULL,oldPalette=NULL,oldSourcePalette=NULL,oldDestinationPalette=NULL;
 HFILE out;WORD caps[4];int actor,mask,axis,plane,frame,w,h,sw,sh,bw,bh,stride,x,y,value,i,got,status=0;
 logFile=_lcreat("C:\\FLW6.LOG",0);out=_lcreat("C:\\FLW6.BIN",0);if(logFile==HFILE_ERROR||out==HFILE_ERROR)return 1;
 _lclose(logFile);_lwrite(out,"FLOWER04",8);screen=GetDC(NULL);deviceScreen=screen;source=CreateCompatibleDC(screen);destination=CreateCompatibleDC(screen);
 caps[0]=GetDeviceCaps(screen,BITSPIXEL);caps[1]=GetDeviceCaps(screen,PLANES);caps[2]=GetDeviceCaps(screen,NUMCOLORS);caps[3]=GetDeviceCaps(screen,SIZEPALETTE);_lwrite(out,(LPCSTR)caps,sizeof(caps));if(!screen||!source||!destination||caps[0]!=8){status=2;goto finish;}
 codePalette.version=0x300;codePalette.count=16;for(i=0;i<16;i++){codePalette.colours[i].peRed=i*17;codePalette.colours[i].peGreen=i*17;codePalette.colours[i].peBlue=i*17;codePalette.colours[i].peFlags=0;}
 palette=CreatePalette((LOGPALETTE*)&codePalette);if(!palette){status=4;goto finish;}
 oldPalette=SelectPalette(screen,palette,FALSE);RealizePalette(screen);oldSourcePalette=SelectPalette(source,palette,FALSE);RealizePalette(source);oldDestinationPalette=SelectPalette(destination,palette,FALSE);RealizePalette(destination);
 SetStretchBltMode(source,COLORONCOLOR);SetStretchBltMode(destination,COLORONCOLOR);SetTextColor(source,RGB(0,0,0));SetBkColor(source,RGB(255,255,255));SetTextColor(destination,RGB(0,0,0));SetBkColor(destination,RGB(255,255,255));
 for(actor=0;actor<4;actor++)for(mask=0;mask<2;mask++)for(axis=0;axis<2;axis++)for(plane=0;plane<(mask?6:2);plane++){
  sw=sources[actor][0];sh=sources[actor][1];bw=actor?sizes[actor][0][0]:sw;bh=actor?sizes[actor][0][1]:sh;stride=((sw*(mask?1:4)+31)/32)*4;
  codeDib.h.biSize=40;codeDib.h.biWidth=sw;codeDib.h.biHeight=sh;codeDib.h.biPlanes=1;codeDib.h.biBitCount=mask?1:4;codeDib.h.biCompression=BI_RGB;codeDib.h.biSizeImage=(DWORD)stride*sh;codeDib.h.biClrUsed=mask?2:16;
  for(i=0;i<(mask?2:16);i++){value=mask?i*255:i*17;codeDib.colours[i].rgbRed=value;codeDib.colours[i].rgbGreen=value;codeDib.colours[i].rgbBlue=value;codeDib.colours[i].rgbReserved=0;}
  for(i=0;i<stride*sh;i++)inputBits[i]=0;
  for(y=0;y<sh;y++)for(x=0;x<sw;x++){value=((axis?y:x)>>(plane*(mask?1:4)))&(mask?1:15);if(mask){if(value)inputBits[(sh-1-y)*stride+x/8]|=0x80>>(x%8);}else inputBits[(sh-1-y)*stride+x/2]|=value<<(x%2?0:4);}
  stage(actor,mask,axis,plane,0,1);backing=CreateBitmap(bw,bh,1,mask?1:8,NULL);if(!backing){status=7;goto finish;}oldSource=SelectObject(source,backing);PatBlt(source,0,0,bw,bh,WHITENESS);
  stage(actor,mask,axis,plane,0,2);got=StretchDIBits(source,0,0,bw,bh,0,0,sw,sh,inputBits,(BITMAPINFO*)&codeDib,DIB_RGB_COLORS,SRCCOPY);if(!got){status=8;goto finish;}
  for(frame=0;frame<(actor?1:8);frame++){w=sizes[actor][frame][0];h=sizes[actor][frame][1];target=CreateBitmap(w,h,1,8,NULL);if(!target){status=9;goto finish;}oldDestination=SelectObject(destination,target);PatBlt(destination,0,0,w,h,mask?WHITENESS:BLACKNESS);
   stage(actor,mask,axis,plane,frame,4);got=StretchBlt(destination,0,0,w,h,source,0,0,bw,bh,mask?SRCAND:SRCPAINT);if(!got){status=10;goto finish;}
   if(!save(out,destination,target,actor,mask,axis,plane,frame,w,h)){status=11;goto finish;}SelectObject(destination,oldDestination);oldDestination=NULL;DeleteObject(target);target=NULL;
  }
  SelectObject(source,oldSource);oldSource=NULL;DeleteObject(backing);backing=NULL;
 }
 {
  HPEN pen=CreatePen(PS_SOLID,1,RGB(0,0,0)),oldPen;HBRUSH oldBrush;
  target=CreateBitmap(8,8,1,8,NULL);oldDestination=SelectObject(destination,target);oldPen=SelectObject(destination,pen);oldBrush=SelectObject(destination,GetStockObject(NULL_BRUSH));
  for(frame=0;frame<12;frame++){
   PatBlt(destination,0,0,8,8,WHITENESS);SetROP2(destination,R2_COPYPEN);
   if(frame==0)Ellipse(destination,0,0,8,8);
   if(frame==1){MoveTo(destination,0,0);LineTo(destination,7,7);}
   if(frame==2){MoveTo(destination,7,0);LineTo(destination,0,7);}
   if(frame==3){MoveTo(destination,0,3);LineTo(destination,7,3);}
   if(frame==4){MoveTo(destination,3,0);LineTo(destination,3,7);}
   if(frame>=5){WORD modes[7]={R2_XORPEN,R2_COPYPEN,R2_XORPEN,R2_NOT,R2_BLACK,R2_WHITE,R2_NOTXORPEN};COLORREF value;SetROP2(destination,modes[frame-5]);value=SetPixel(destination,3,3,(frame==7||frame==9)?RGB(255,255,255):RGB(0,0,0));stage(4,2,modes[frame-5],(WORD)(value>>16),frame,(WORD)value);}
   if(!save(out,destination,target,4,1,2,0,frame,8,8)){status=12;goto finish;}
  }
  SelectObject(destination,oldBrush);SelectObject(destination,oldPen);DeleteObject(pen);SelectObject(destination,oldDestination);oldDestination=NULL;DeleteObject(target);target=NULL;
 }
 {
  HPEN pen=CreatePen(PS_SOLID,1,RGB(0,0,0)),oldPen;HBRUSH oldBrush;HBITMAP saved,oldSaved;DWORD viewport;
  saved=CreateBitmap(8,8,1,8,NULL);oldSaved=SelectObject(source,saved);BitBlt(source,0,0,8,8,screen,600,400,SRCCOPY);
  target=CreateBitmap(8,8,1,8,NULL);oldDestination=SelectObject(destination,target);oldPen=SelectObject(screen,pen);oldBrush=SelectObject(screen,GetStockObject(NULL_BRUSH));
  viewport=GetViewportOrg(screen);SetViewportOrg(screen,600,400);
  for(frame=0;frame<12;frame++){
   PatBlt(screen,0,0,8,8,WHITENESS);SetROP2(screen,R2_COPYPEN);
   if(frame==0)Ellipse(screen,0,0,8,8);
   if(frame==1){MoveTo(screen,0,0);LineTo(screen,7,7);}
   if(frame==2){MoveTo(screen,7,0);LineTo(screen,0,7);}
   if(frame==3){MoveTo(screen,0,3);LineTo(screen,7,3);}
   if(frame==4){MoveTo(screen,3,0);LineTo(screen,3,7);}
   if(frame>=5){WORD modes[7]={R2_XORPEN,R2_COPYPEN,R2_XORPEN,R2_NOT,R2_BLACK,R2_WHITE,R2_NOTXORPEN};COLORREF value;SetROP2(screen,modes[frame-5]);value=SetPixel(screen,3,3,(frame==7||frame==9)?RGB(255,255,255):RGB(0,0,0));stage(5,2,modes[frame-5],(WORD)(value>>16),frame,(WORD)value);}
   BitBlt(destination,0,0,8,8,screen,0,0,SRCCOPY);
   if(!save(out,screen,target,5,1,2,0,frame,8,8)){status=13;goto finish;}
  }
  SetROP2(screen,R2_COPYPEN);BitBlt(screen,0,0,8,8,source,0,0,SRCCOPY);SetViewportOrg(screen,(short)LOWORD(viewport),(short)HIWORD(viewport));
  SelectObject(screen,oldBrush);SelectObject(screen,oldPen);DeleteObject(pen);SelectObject(destination,oldDestination);oldDestination=NULL;DeleteObject(target);target=NULL;SelectObject(source,oldSaved);DeleteObject(saved);
 }
 finish:stage(0,0,0,0,0,90);if(oldSource)SelectObject(source,oldSource);if(oldDestination)SelectObject(destination,oldDestination);if(backing)DeleteObject(backing);if(target)DeleteObject(target);
 if(palette){SelectPalette(source,oldSourcePalette,FALSE);SelectPalette(destination,oldDestinationPalette,FALSE);SelectPalette(screen,oldPalette,FALSE);RealizePalette(screen);}if(source)DeleteDC(source);if(destination)DeleteDC(destination);if(palette)DeleteObject(palette);if(screen)ReleaseDC(NULL,screen);
 stage(0,0,0,0,0,100+status);_lwrite(out,status?"FAILED!!":"COMPLETE",8);_lclose(out);return status;
}

#include <windows.h>
static BYTE fileBits[4096],destBits[4096];
static void record(HFILE out,WORD kind,WORD a,WORD b,WORD c,HBITMAP bitmap){BITMAP info;WORD h[8];LONG got;GetObject(bitmap,sizeof(info),&info);got=GetBitmapBits(bitmap,sizeof(destBits),destBits);if(got<0||got>sizeof(destBits))got=0;h[0]=kind;h[1]=a;h[2]=b;h[3]=c;h[4]=info.bmWidthBytes;h[5]=info.bmHeight;h[6]=info.bmBitsPixel;h[7]=(WORD)got;_lwrite(out,(LPCSTR)h,16);_lwrite(out,(LPCSTR)destBits,(WORD)got);}
int PASCAL WinMain(HINSTANCE c,HINSTANCE p,LPSTR cmd,int show){
 HFILE out,input;HDC screen,src,dst;HBITMAP mono,target,oldSrc,oldDst;HPALETTE pal,oldScreen,oldSrcPal,oldDstPal;int g,ret,x,y,offset,sw,sh,dw,dh,n;WORD caps[4];BITMAPFILEHEADER *file;BITMAPINFO *info;COLORREF color;
 out=_lcreat("C:\\BANKREP.BIN",0);if(out==HFILE_ERROR)return 1;_lwrite(out,"BANKREP1",8);screen=GetDC(NULL);src=CreateCompatibleDC(screen);dst=CreateCompatibleDC(screen);caps[0]=GetDeviceCaps(screen,BITSPIXEL);caps[1]=GetDeviceCaps(screen,PLANES);caps[2]=GetDeviceCaps(screen,NUMCOLORS);caps[3]=GetDeviceCaps(screen,SIZEPALETTE);_lwrite(out,(LPCSTR)caps,8);
 input=_lopen("A:\\PAL2.PAL",OF_READ);if(input==HFILE_ERROR)return 2;_lread(input,fileBits,sizeof(fileBits));_lclose(input);pal=CreatePalette((LOGPALETTE*)fileBits);if(!pal)return 3;
 oldScreen=SelectPalette(screen,pal,FALSE);RealizePalette(screen);oldSrcPal=SelectPalette(src,pal,FALSE);RealizePalette(src);oldDstPal=SelectPalette(dst,pal,FALSE);RealizePalette(dst);
 for(g=0;g<3;g++){
  sw=g==2?74:55;sh=g==2?26:55;dw=g==2?62:46;dh=g==2?22:46;
  input=_lopen(g==2?"A:\\HORIZ.BMP":g?"A:\\SHIPRAW.BMP":"A:\\SHIP.BMP",OF_READ);if(input==HFILE_ERROR)return 4;_lread(input,fileBits,sizeof(fileBits));_lclose(input);file=(BITMAPFILEHEADER*)fileBits;offset=(WORD)file->bfOffBits;info=(BITMAPINFO*)(fileBits+sizeof(BITMAPFILEHEADER));
  target=CreateCompatibleBitmap(screen,dw,dh);oldDst=SelectObject(dst,target);SetStretchBltMode(dst,COLORONCOLOR);PatBlt(dst,0,0,dw,dh,BLACKNESS);ret=StretchDIBits(dst,0,0,dw,dh,0,0,sw,sh,fileBits+offset,info,DIB_RGB_COLORS,SRCCOPY);record(out,g==2?10:g?9:7,ret,offset,(WORD)info->bmiHeader.biCompression,target);
  for(y=0;y<dh;y++)for(x=0;x<dw;x++){color=GetPixel(dst,x,y);_lwrite(out,(LPCSTR)&color,4);}
  SelectObject(dst,oldDst);DeleteObject(target);
 }
 for(n=0;n<2;n++){sw=n?74:55;sh=n?26:55;dw=n?62:46;dh=n?22:46;
 input=_lopen(n?"A:\\HORMSK.BMP":"A:\\MASK.BMP",OF_READ);if(input==HFILE_ERROR)return 5;_lread(input,fileBits,sizeof(fileBits));_lclose(input);file=(BITMAPFILEHEADER*)fileBits;offset=(WORD)file->bfOffBits;info=(BITMAPINFO*)(fileBits+sizeof(BITMAPFILEHEADER));
 mono=CreateBitmap(dw,dh,1,1,NULL);oldSrc=SelectObject(src,mono);SetTextColor(src,RGB(0,0,0));SetBkColor(src,RGB(255,255,255));SetStretchBltMode(src,COLORONCOLOR);PatBlt(src,0,0,dw,dh,BLACKNESS);ret=StretchDIBits(src,0,0,dw,dh,0,0,sw,sh,fileBits+offset,info,DIB_RGB_COLORS,SRCCOPY);record(out,n?11:8,ret,offset,0,mono);SelectObject(src,oldSrc);DeleteObject(mono);
 }
 /* Every selected palette is restored before deleting any DC/palette. */
 SelectPalette(src,oldSrcPal,FALSE);SelectPalette(dst,oldDstPal,FALSE);SelectPalette(screen,oldScreen,FALSE);RealizePalette(screen);DeleteDC(src);DeleteDC(dst);ReleaseDC(NULL,screen);DeleteObject(pal);
 _lwrite(out,"COMPLETE",8);_lclose(out);return 0;
}

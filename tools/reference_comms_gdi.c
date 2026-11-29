#include <windows.h>
static BYTE fileBits[4096],destBits[4096],barBits[512];
static struct{BITMAPINFOHEADER h;RGBQUAD colors[2];} dib;
static int widths[10]={20,31,35,25,34,23,34,22,33,24},heights[10]={32,33,35,34,35,28,34,29,34,28};
static void record(HFILE out,WORD kind,WORD a,WORD b,WORD c,HBITMAP bitmap){BITMAP info;WORD h[8];LONG got;GetObject(bitmap,sizeof(info),&info);got=GetBitmapBits(bitmap,sizeof(destBits),destBits);if(got<0||got>sizeof(destBits))got=0;h[0]=kind;h[1]=a;h[2]=b;h[3]=c;h[4]=info.bmWidthBytes;h[5]=info.bmHeight;h[6]=info.bmBitsPixel;h[7]=(WORD)got;_lwrite(out,(LPCSTR)h,16);_lwrite(out,(LPCSTR)destBits,(WORD)got);}
int PASCAL WinMain(HINSTANCE c,HINSTANCE p,LPSTR cmd,int show){
 HFILE out,input;HDC screen,src;HBITMAP mono,oldSrc;int x,y,bit,g,sw,sh,stride,ret,offset;WORD caps[4];BITMAPFILEHEADER *file;BITMAPINFO *info;static char name[]="A:\\G0.BMP";
 out=_lcreat("C:\\COMMSART.BIN",0);if(out==HFILE_ERROR)return 1;_lwrite(out,"COMMSAR1",8);screen=GetDC(NULL);src=CreateCompatibleDC(screen);caps[0]=GetDeviceCaps(screen,BITSPIXEL);caps[1]=GetDeviceCaps(screen,PLANES);caps[2]=GetDeviceCaps(screen,NUMCOLORS);caps[3]=GetDeviceCaps(screen,SIZEPALETTE);_lwrite(out,(LPCSTR)caps,8);
 mono=CreateBitmap(86,108,1,1,NULL);oldSrc=SelectObject(src,mono);SetTextColor(src,RGB(0,0,0));SetBkColor(src,RGB(136,119,144));SetStretchBltMode(src,COLORONCOLOR);
 input=_lopen("A:\\LOGO.BMP",OF_READ);if(input==HFILE_ERROR)return 2;_lread(input,fileBits,sizeof(fileBits));_lclose(input);file=(BITMAPFILEHEADER*)fileBits;offset=(WORD)file->bfOffBits;info=(BITMAPINFO*)(fileBits+sizeof(BITMAPFILEHEADER));ret=StretchDIBits(src,0,0,86,108,0,0,86,108,fileBits+offset,info,DIB_RGB_COLORS,SRCCOPY);record(out,5,0,ret,offset,mono);BitBlt(src,0,0,86,108,src,0,0,NOTSRCCOPY);record(out,5,1,0,0,mono);SelectObject(src,oldSrc);DeleteObject(mono);
 mono=CreateBitmap(281,35,1,1,NULL);SelectObject(src,mono);SetTextColor(src,RGB(0,0,0));SetBkColor(src,RGB(255,255,255));SetStretchBltMode(src,COLORONCOLOR);x=0;
 for(g=0;g<10;g++){name[4]='0'+g;input=_lopen(name,OF_READ);if(input==HFILE_ERROR)return 3;_lread(input,fileBits,sizeof(fileBits));_lclose(input);file=(BITMAPFILEHEADER*)fileBits;offset=(WORD)file->bfOffBits;info=(BITMAPINFO*)(fileBits+sizeof(BITMAPFILEHEADER));sw=(int)info->bmiHeader.biWidth;sh=(int)info->bmiHeader.biHeight;ret=StretchDIBits(src,x,0,sw,35,0,0,sw,sh,fileBits+offset,info,DIB_RGB_COLORS,SRCCOPY);x+=sw;}
 record(out,6,x,0,0,mono);SelectObject(src,oldSrc);DeleteObject(mono);
 mono=CreateBitmap(20,21,1,1,NULL);SelectObject(src,mono);SetStretchBltMode(src,COLORONCOLOR);input=_lopen("A:\\TILE.BMP",OF_READ);if(input==HFILE_ERROR)return 4;_lread(input,fileBits,sizeof(fileBits));_lclose(input);file=(BITMAPFILEHEADER*)fileBits;offset=(WORD)file->bfOffBits;info=(BITMAPINFO*)(fileBits+sizeof(BITMAPFILEHEADER));ret=StretchDIBits(src,0,0,20,21,0,0,20,21,fileBits+offset,info,DIB_RGB_COLORS,SRCCOPY);record(out,12,ret,0,0,mono);SelectObject(src,oldSrc);DeleteObject(mono);
 dib.h.biSize=sizeof(BITMAPINFOHEADER);dib.h.biPlanes=1;dib.h.biBitCount=1;dib.h.biCompression=BI_RGB;dib.colors[1].rgbRed=dib.colors[1].rgbGreen=dib.colors[1].rgbBlue=255;
 for(g=0;g<10;g++){
  sw=widths[g];sh=heights[g];stride=((sw+31)/32)*4;dib.h.biWidth=sw;dib.h.biHeight=sh;dib.h.biSizeImage=stride*sh;
  for(x=0;x<sizeof(barBits);x++)barBits[x]=0;
  for(y=0;y<sh;y++)for(bit=0;bit<6;bit++)if((y>>bit)&1)barBits[y*stride+bit/8]|=0x80>>(bit%8);
  mono=CreateBitmap(sw,35,1,1,NULL);SelectObject(src,mono);SetStretchBltMode(src,COLORONCOLOR);ret=StretchDIBits(src,0,0,sw,35,0,0,sw,sh,barBits,(BITMAPINFO*)&dib,DIB_RGB_COLORS,SRCCOPY);record(out,13,g,sh,ret,mono);SelectObject(src,oldSrc);DeleteObject(mono);
 }
 DeleteDC(src);ReleaseDC(NULL,screen);_lwrite(out,"COMPLETE",8);_lclose(out);return 0;
}

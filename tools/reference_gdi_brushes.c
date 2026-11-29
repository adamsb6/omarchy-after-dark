/* Native reference probe only: build with Win16 OpenWatcom and run inside the
 * isolated Windows3.11 reference VM. Writes C:\WDITH64.BIN, then exits.
 * See docs/reference-vm.md. No original module or system configuration changes. */
#include <windows.h>
static BYTE bits[32];
int PASCAL WinMain(HINSTANCE current,HINSTANCE previous,LPSTR command,int show) {
    HDC screen,dc;HBITMAP bitmap,oldBitmap;HPEN pen,oldPen;HBRUSH brush,oldBrush;
    HFILE file;BITMAP info;WORD header[10],record[4];int origin,gray,x,y;COLORREF color;LONG got;
    file=_lcreat("C:\\WDITH64.BIN",0);if(file==HFILE_ERROR)return 1;
    screen=GetDC(NULL);dc=CreateCompatibleDC(screen);bitmap=CreateBitmap(16,16,1,1,NULL);
    if(!screen||!dc||!bitmap){_lclose(file);return 2;}
    oldBitmap=SelectObject(dc,bitmap);GetObject(bitmap,sizeof(info),&info);
    _lwrite(file,"WDITHER1",8);
    header[0]=16;header[1]=16;header[2]=info.bmWidthBytes;header[3]=info.bmPlanes;header[4]=info.bmBitsPixel;
    header[5]=GetDeviceCaps(screen,BITSPIXEL);header[6]=GetDeviceCaps(screen,PLANES);header[7]=64;header[8]=256;header[9]=32;
    _lwrite(file,(LPCSTR)header,sizeof(header));
    for(origin=0;origin<64;origin++)for(gray=0;gray<256;gray++) {
        x=origin%8;y=origin/8;
        SetViewportOrg(dc,0,0);PatBlt(dc,0,0,16,16,BLACKNESS);
        color=RGB(gray,gray,gray);pen=CreatePen(PS_SOLID,1,color);brush=CreateSolidBrush(color);
        oldPen=SelectObject(dc,pen);oldBrush=SelectObject(dc,brush);SetTextColor(dc,color);
        SetViewportOrg(dc,x,y);SetBrushOrg(dc,x%8,y%8);
        if(!PatBlt(dc,-x,-y,16,16,PATCOPY)){_lclose(file);return 3;}
        got=GetBitmapBits(bitmap,sizeof(bits),bits);
        record[0]=x;record[1]=y;record[2]=gray;record[3]=(WORD)got;
        _lwrite(file,(LPCSTR)record,sizeof(record));_lwrite(file,(LPCSTR)bits,sizeof(bits));
        SelectObject(dc,oldPen);SelectObject(dc,oldBrush);DeleteObject(pen);DeleteObject(brush);
    }
    _lwrite(file,"COMPLETE",8);_lclose(file);
    SelectObject(dc,oldBitmap);DeleteObject(bitmap);DeleteDC(dc);ReleaseDC(NULL,screen);return 0;
}

// Manual CPU benchmark for the production full-resolution palette conversion.
// Reports conversion time, not overall screensaver FPS. No CI timing threshold.
import{readFileSync}from'node:fs';import vm from'node:vm';import{performance}from'node:perf_hooks';
const root=new URL('../',import.meta.url),window={addEventListener(){},AfterDark:{define(){},setting:()=>null}};
vm.runInNewContext(readFileSync(new URL('all/modules/startrek.js',root),'utf8'),{window,console});
const sim=new window.AfterDarkStarTrek({}),palette=JSON.parse(readFileSync(new URL('all/art/startrek/tholian-web/index.json',root))).webSource.palette;
for(const [width,height]of[[640,480],[1920,1080],[2560,1440]]){
 const surface=sim.tholianWebSurface(width,height,0),output=new Uint8ClampedArray(width*height*4);
 for(let i=0;i<surface.pixels.length;i++)surface.pixels[i]=i%46===45?255:i%46;
 for(let i=0;i<3;i++)sim.tholianWebRgba(surface,palette,output);
 const start=performance.now();for(let i=0;i<30;i++)sim.tholianWebRgba(surface,palette,output);
 console.log(JSON.stringify({width,height,millisecondsPerConversion:(performance.now()-start)/30}));
}

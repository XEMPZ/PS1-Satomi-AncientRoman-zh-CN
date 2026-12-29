import java.nio.file.*;
import java.awt.Point;
import javax.imageio.ImageIO;
import java.util.*;
import jpsxdec.psxvideo.encode.*;
import jpsxdec.psxvideo.bitstreams.*;
import jpsxdec.psxvideo.bitstreams.BitStreamUncompressor_STRv2.BitStreamCompressor_STRv2;
import jpsxdec.psxvideo.mdec.*;

public class CaptionCodec {
 public static void main(String[] args) throws Exception{
   Path dir=Path.of(args.length==0?"caption":args[0]);
   for(String job:Files.readAllLines(dir.resolve("jobs.txt"))){
     String[] p=job.split(" ");
     int id=Integer.parseInt(p[0]),cap=Integer.parseInt(p[1]);
     int limit=Integer.parseInt(p[2]);
     Path out=dir.resolve(id+".bs");
     byte[] orig=Files.readAllBytes(Path.of("movie",id+".bs"));
     var a=new BitStreamAnalysis(orig,320,240);
     var frame=new ParsedMdecImage(a.makeNewStream(),320,240);
     var im=ImageIO.read(dir.resolve(id+".png").toFile());
     var pix=new PsxYCbCrImage(im);
     var blocks=new ArrayList<Point>();
     for(int j=3;j<p.length;j++){
       int t=Integer.parseInt(p[j]);
       blocks.add(new Point(t%20,t/20));
     }
     int base=a.getFrameQuantizationScale();
     var encoder=new MdecEncoder(frame,pix,blocks);
     for(int q=base;q<=32;q++){
       if(q==base+1)encoder=new MdecEncoder(pix,320,240);
       int[] qs=new int[6]; Arrays.fill(qs,q);
       for(var mb:encoder)mb.setToFullEncode(qs);
       byte[] bs;
       try {bs=new BitStreamCompressor_STRv2(300,q).compress(encoder.getStream());}
       catch(MdecException.TooMuchEnergy e){continue;}
       if(bs.length>cap || (bs[0]&255)+256*(bs[1]&255)>limit)continue;
       Files.write(out,bs);
       System.out.println(id+","+base+","+q+","+bs.length+","+cap+","+(q==base));
       break;
     }
     if(!Files.exists(out))throw new IllegalStateException(job);
   }
 }
}

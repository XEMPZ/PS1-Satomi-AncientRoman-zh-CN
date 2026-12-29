import java.io.*;
import java.nio.file.*;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.util.Arrays;
import jpsxdec.psxvideo.encode.*;
import jpsxdec.psxvideo.bitstreams.*;
import jpsxdec.psxvideo.bitstreams.BitStreamUncompressor_STRv2.BitStreamCompressor_STRv2;
import jpsxdec.psxvideo.mdec.*;
import jpsxdec.psxvideo.mdec.idct.PsxMdecIDCT_int;

public class StrCodec {
  // Only PSX media library calls perform DCT, RLE, VLC and inverse decoding.
  public static void main(String[] args) throws Exception {
    var decoder = new MdecDecoder_int(new PsxMdecIDCT_int(),320,240);
    int[] rgb=new int[320*240];
    var img=new BufferedImage(320,240,BufferedImage.TYPE_INT_RGB);
    var folder=Path.of(args[0]);
    boolean encode=args.length==1;
    for(String line:Files.readAllLines(folder.resolve("jobs.txt"))){
      var job=line.split(" ");
      int frame=Integer.parseInt(job[0]), cap=Integer.parseInt(job[1]);
      var path=folder.resolve(frame+".bs");
      if(encode){
        var src=ImageIO.read(folder.resolve(frame+".png").toFile());
        var enc=new MdecEncoder(new PsxYCbCrImage(src),320,240);
        if(enc.getMacroBlockCount()!=300) throw new IOException();
        for(int q=3;q<=32;q++){
          int[] qs=new int[6];Arrays.fill(qs,q);
          for(var mb:enc)mb.setToFullEncode(qs);
          byte[] bs=new BitStreamCompressor_STRv2(300,q).compress(enc.getStream());
          if(bs.length>cap || ((bs[0]&255)+256*(bs[1]&255))>15328)continue;
          Files.write(path,bs);
          break;
        }
      }
      byte[] bytes=Files.readAllBytes(path);
      var a=new BitStreamAnalysis(bytes,320,240);
      if(!a.isBitStreamClass(BitStreamUncompressor_STRv2.class)||!a.hasCorrectPaddingBits()||
         a.calculateMdecHalfCeiling32()!=((bytes[0]&255)+256*(bytes[1]&255))||
         a.calculateUsedBytesRoundUp4()>cap || bytes.length>cap)
         throw new IOException("invalid BS "+frame);
      decoder.decode(a.makeNewStream());
      decoder.readDecodedRgb(320,240,rgb);
      img.setRGB(0,0,320,240,rgb,0,320);
      if(!encode || frame%50==0)ImageIO.write(img,"png",folder.resolve("decoded"+frame+".png").toFile());
      System.out.printf("%d,%d,%d,%d,%d,%d%n",frame,cap,bytes.length,a.calculateUsedBytesRoundUp4(),a.getMdecCodeCount(),a.getFrameQuantizationScale());
    }
  }
}

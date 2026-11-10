import android.graphics.Bitmap;
import android.os.Parcel;
import android.os.SharedMemory;
public final class PamBitmapParcelProbe {
 public static void main(String[] args) {
  for(int bytes:new int[]{128,4096,65536,404352}){
   try(SharedMemory m=SharedMemory.create("pam-generated-shared-probe",bytes)){
    System.out.println("SHARED_OK bytes="+bytes+" size="+m.getSize());
   }catch(Throwable e){System.out.println("SHARED_FAIL bytes="+bytes+" cause="+e);e.printStackTrace();}
  }
  for(int[] size:new int[][]{{8,8},{32,32},{64,64},{216,468}}){
   Bitmap b=Bitmap.createBitmap(size[0],size[1],Bitmap.Config.ARGB_8888);b.eraseColor(0xffc8a080);
   for(int variant=0;variant<2;variant++){
    Parcel p=Parcel.obtain();Bitmap source=b;
    try{
     if(variant==1)source=b.asShared();
     long t=System.nanoTime();source.writeToParcel(p,0);long elapsed=System.nanoTime()-t;
     p.setDataPosition(0);Bitmap read=Bitmap.CREATOR.createFromParcel(p);
     if(read==null||read.getPixel(0,0)!=0xffc8a080)throw new AssertionError("roundtrip differs");
     System.out.println("PARCEL_OK size="+size[0]+"x"+size[1]+" shared="+(variant==1)+" bytes="+p.dataSize()+" elapsed_ns="+elapsed+" fds="+p.hasFileDescriptors());read.recycle();
    }catch(Throwable e){System.out.println("PARCEL_FAIL size="+size[0]+"x"+size[1]+" shared="+(variant==1)+" cause="+e);e.printStackTrace();}
    finally{p.recycle();if(source!=b)source.recycle();}
   }
   b.recycle();
  }
 }
}

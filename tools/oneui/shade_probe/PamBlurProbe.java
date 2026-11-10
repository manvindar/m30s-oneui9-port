import android.graphics.Bitmap;
import java.lang.reflect.Method;
public final class PamBlurProbe {
 public static void main(String[] args) throws Exception {
  Class<?> c=Class.forName("com.samsung.android.graphics.SemGfxImageFilter");
  Object f=c.getConstructor().newInstance();
  Bitmap b=Bitmap.createBitmap(216,468,Bitmap.Config.ARGB_8888);
  int[] pixels=new int[216*468];
  for(int y=0;y<468;y++)for(int x=0;x<216;x++)pixels[y*216+x]=((x/12+y/12)%2==0)?0xffe0c0a0:0xff204060;
  b.setPixels(pixels,0,216,0,0,216,468);
  c.getMethod("setBlurRadius",float.class).invoke(f,30f);
  Method apply=c.getMethod("applyToBitmap",Bitmap.class);
  for(int i=0;i<4;i++){
   long t=System.nanoTime(); Bitmap out=(Bitmap)apply.invoke(f,b);
   long elapsed=System.nanoTime()-t;
   if(out==null)throw new AssertionError("null blurred bitmap");
   int[] actual=new int[pixels.length];out.getPixels(actual,0,216,0,0,216,468);
   int changed=0;for(int j=0;j<actual.length;j++)if(actual[j]!=pixels[j])changed++;
   System.out.println("round="+i+" size="+out.getWidth()+"x"+out.getHeight()+" changed="+changed+" elapsed_ns="+elapsed);
   if(changed==0)throw new AssertionError("filter unchanged");
   if(out!=b)out.recycle();
  }
  b.recycle();System.out.println("GENERATED_BITMAP_FILTER_PASS");
 }
}

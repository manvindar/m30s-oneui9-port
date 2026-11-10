import android.graphics.Bitmap;
import android.os.IBinder;
public final class PamLocalCaptureProbe {
 public static void main(String[] args)throws Exception {
  Class<?> surface=Class.forName("android.view.SurfaceControl");
  long[] ids=(long[])surface.getMethod("getPhysicalDisplayIds").invoke(null);
  if(ids.length!=1)throw new AssertionError("Expected one physical display, got "+ids.length);
  IBinder token=(IBinder)surface.getMethod("getPhysicalDisplayToken",long.class).invoke(null,ids[0]);
  Class<?> builder=Class.forName("android.window.ScreenCaptureInternal$DisplayCaptureArgs$Builder");
  Class<?> arguments=Class.forName("android.window.ScreenCaptureInternal$DisplayCaptureArgs");
  Class<?> capture=Class.forName("android.window.ScreenCaptureInternal");
  Object b=builder.getConstructor(IBinder.class).newInstance(token);
  builder.getMethod("setSize",int.class,int.class).invoke(b,216,468);
  Object a=builder.getMethod("build").invoke(b);
  long start=System.nanoTime();Object result=capture.getMethod("captureDisplay",arguments).invoke(null,a);
  if(result==null)throw new AssertionError("Capture returned null");
  Bitmap hardware=(Bitmap)result.getClass().getMethod("asBitmap").invoke(result);
  if(hardware==null)throw new AssertionError("No bitmap from hardware buffer");
  Bitmap software=hardware.copy(Bitmap.Config.ARGB_8888,false);
  if(software==null)throw new AssertionError("Hardware copy returned null");
  long copyEnd=System.nanoTime();
  Class<?> filter=Class.forName("com.samsung.android.graphics.SemGfxImageFilter");Object f=filter.getConstructor().newInstance();
  filter.getMethod("setBlurRadius",float.class).invoke(f,30f);
  Bitmap output=(Bitmap)filter.getMethod("applyToBitmap",Bitmap.class).invoke(f,software);
  if(output==null)throw new AssertionError("Filter returned null");
  System.out.println("LOCAL_CAPTURE_AND_FILTER_PASS size="+software.getWidth()+"x"+software.getHeight()+" capture_copy_ns="+(copyEnd-start)+" filter_init_apply_ns="+(System.nanoTime()-copyEnd));
  if(output!=software)output.recycle();software.recycle();hardware.recycle();
  Object buffer=result.getClass().getMethod("getHardwareBuffer").invoke(result);
  buffer.getClass().getMethod("close").invoke(buffer);
 }
}

package m30s;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Point;
import android.graphics.Rect;
import android.os.Process;
import android.os.SystemClock;
import android.util.Log;
import android.view.Display;
import android.view.View;
import java.io.BufferedReader;
import java.io.FileReader;
import java.lang.reflect.Array;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.ObjIntConsumer;

/** Owner-device SystemUI screenshot transport only. No native or policy changes. */
public final class SceneCapture {
 private static final String TAG="M30sSceneCapture";
 private static final long TIMEOUT_MS=500;
 private static final AtomicBoolean IN_FLIGHT=new AtomicBoolean();
 // A missing callback retains at most one listener and closes the gate until restart.
 private static volatile Object PENDING_LISTENER;
 private static final ExecutorService DISPATCH=Executors.newSingleThreadExecutor(r->{Thread t=new Thread(r,"M30sCapture");t.setDaemon(true);return t;});

 private SceneCapture(){}
 private static String domain()throws Exception {
  try(BufferedReader r=new BufferedReader(new FileReader("/proc/self/attr/current"))){return r.readLine().replace("\0","").trim();}
 }
 private static final class Roots {
  final Object layers;final List<Object> surfaces;final String names;
  Roots(Object a,List<Object> s,String n){layers=a;surfaces=s;names=n;}
 }
 private static Roots roots(int displayId)throws Exception {
  Class<?> global=Class.forName("android.view.WindowManagerGlobal");
  Object g=global.getMethod("getInstance").invoke(null);
  String[] names=(String[])global.getMethod("getViewRootNames").invoke(g);
  Class<?> sc=Class.forName("android.view.SurfaceControl");
  Method isValid=sc.getMethod("isValid");List<Object> list=new ArrayList<>();
  boolean shade=false;StringBuilder used=new StringBuilder();
  for(String name:names){
   View view=(View)global.getMethod("getRootView",String.class).invoke(g,name);
   if(view==null || view.getDisplay()==null || view.getDisplay().getDisplayId()!=displayId)continue;
   Object root=View.class.getMethod("getViewRootImpl").invoke(view);
   if(root==null)continue;
   Object surface=Class.forName("android.view.ViewRootImpl").getMethod("getSurfaceControl").invoke(root);
   if(surface==null || !((Boolean)isValid.invoke(surface)))continue;
   list.add(surface);used.append(name).append(';');
   if(name.contains("NotificationShade"))shade=true;
  }
  if(!shade || list.isEmpty())throw new IllegalStateException("No valid own NotificationShade surface to exclude");
  Object layers=Array.newInstance(sc,list.size());for(int i=0;i<list.size();i++)Array.set(layers,i,list.get(i));
  return new Roots(layers,list,used.toString());
 }
 private static boolean sameRoots(Roots a,Roots b)throws Exception {
  if(a.surfaces.size()!=b.surfaces.size() || !a.names.equals(b.names))return false;
  Method same=Class.forName("android.view.SurfaceControl").getMethod("isSameSurface",Class.forName("android.view.SurfaceControl"));
  for(int i=0;i<a.surfaces.size();i++)if(!((Boolean)same.invoke(a.surfaces.get(i),b.surfaces.get(i))))return false;
  return true;
 }
 private static final class Owned implements AutoCloseable {
  final Object result;final AtomicBoolean closed=new AtomicBoolean();
  Owned(Object r){result=r;}
  private void closeBuffer(Object buffer)throws Exception {if(buffer!=null)buffer.getClass().getMethod("close").invoke(buffer);}
  public void close(){
   if(!closed.compareAndSet(false,true))return;
   try{closeBuffer(result.getClass().getMethod("getHardwareBuffer").invoke(result));}
   catch(Exception e){Log.w(TAG,"primary buffer close failed",e);}
   try{
    java.lang.reflect.Field field=result.getClass().getDeclaredField("mGainmap");field.setAccessible(true);closeBuffer(field.get(result));
   }catch(NoSuchFieldException ignored){}catch(Exception e){Log.w(TAG,"gainmap close failed",e);}
  }
 }
 public static Bitmap capture(Context context){
  CaptureTicket<Owned> ticket=new CaptureTicket<>();Owned owned=null;Bitmap hardware=null,software=null;
  long start=SystemClock.elapsedRealtimeNanos();Object listener=null;
  if(!IN_FLIGHT.compareAndSet(false,true))return null;
  CaptureFlight flight=new CaptureFlight(IN_FLIGHT,()->PENDING_LISTENER=null);boolean dispatched=false;
  try{
   int uid=Process.myUid();String label=domain();
   if(uid!=10168 || context.getApplicationInfo().uid!=uid || !"com.android.systemui".equals(context.getPackageName()) || !label.startsWith("u:r:platform_app:"))
    throw new SecurityException("Unexpected caller uid/package/domain");
   if(context.checkPermission("android.permission.READ_FRAME_BUFFER",Process.myPid(),uid)!=PackageManager.PERMISSION_GRANTED || context.checkPermission("android.permission.ACCESS_SURFACE_FLINGER",Process.myPid(),uid)!=PackageManager.PERMISSION_GRANTED)
    throw new SecurityException("Existing capture permissions unavailable");
   Display display=context.getDisplay();if(display==null || display.getDisplayId()!=0)throw new IllegalStateException("Unsupported display");
   Point size=new Point();display.getRealSize(size);int rotation=display.getRotation();
   if(size.x<=0 || size.y<=0 || size.x%5!=0 || size.y%5!=0)throw new IllegalStateException("Unexpected capture dimensions");
   Roots excluded=roots(display.getDisplayId());
   Class<?> capture=Class.forName("android.window.ScreenCaptureInternal");
   Class<?> builder=Class.forName("android.window.ScreenCaptureInternal$CaptureArgs$Builder");
   Class<?> argsClass=Class.forName("android.window.ScreenCaptureInternal$CaptureArgs");
   Class<?> listenerClass=Class.forName("android.window.ScreenCaptureInternal$ScreenCaptureListener");
   Object b=builder.getConstructor().newInstance();
   builder.getMethod("setFrameScale",float.class).invoke(b,0.2f);
   builder.getMethod("setSourceCrop",Rect.class).invoke(b,new Rect(0,0,size.x,size.y));
   builder.getMethod("setExcludeLayers",excluded.layers.getClass()).invoke(b,new Object[]{excluded.layers});
   builder.getMethod("setSecureContentPolicy",int.class).invoke(b,0); // Pinned framework: REDACT.
   builder.getMethod("setProtectedContentPolicy",int.class).invoke(b,0); // Pinned framework: REDACT.
   builder.getMethod("setIncludeSystemOverlays",boolean.class).invoke(b,false);
   Object args=builder.getMethod("build").invoke(b);
   ObjIntConsumer<Object> callback=(result,status)->{
    try{ticket.complete(result==null?null:new Owned(result),status);}
    finally{flight.callbackFinished();}
   };
   listener=listenerClass.getConstructor(ObjIntConsumer.class).newInstance(callback);
   PENDING_LISTENER=listener;
   Class<?> wmg=Class.forName("android.view.WindowManagerGlobal");
   Object service=wmg.getMethod("getWindowManagerService").invoke(null);
   final Method call=Class.forName("android.view.IWindowManager").getMethod("captureDisplay",int.class,argsClass,listenerClass);
   final Object callbackListener=listener,captureArgs=args;final int displayId=display.getDisplayId();
   DISPATCH.execute(()->{
    try{call.invoke(service,displayId,captureArgs,callbackListener);}
    catch(Throwable e){ticket.complete(null,-1);Log.w(TAG,"capture dispatch failed "+e);}
    finally{java.lang.ref.Reference.reachabilityFence(callbackListener);flight.producerFinished();}
   });dispatched=true;
   long remaining=Math.max(0,TIMEOUT_MS-(SystemClock.elapsedRealtimeNanos()-start)/1000000);
   owned=ticket.await(remaining);if(owned==null)throw new IllegalStateException("Capture timeout/error");
   if((Boolean)owned.result.getClass().getMethod("containsSecureLayers").invoke(owned.result))throw new SecurityException("Secure layers returned");
   hardware=(Bitmap)owned.result.getClass().getMethod("asBitmap").invoke(owned.result);
   if(hardware==null)throw new IllegalStateException("Null hardware bitmap");
   software=hardware.copy(Bitmap.Config.ARGB_8888,false);
   Point after=new Point();display.getRealSize(after);
   if(software==null || software.getWidth()!=size.x/5 || software.getHeight()!=size.y/5 || after.x!=size.x || after.y!=size.y || display.getRotation()!=rotation || !sameRoots(excluded,roots(display.getDisplayId())))
    throw new IllegalStateException("Scene dimensions/own surfaces changed during capture");
   Log.i(TAG,"capture PASS uid="+uid+" domain="+label+" display="+display.getDisplayId()+" size="+software.getWidth()+"x"+software.getHeight()+" excluded="+excluded.names+" secure=false elapsed_ns="+(SystemClock.elapsedRealtimeNanos()-start));
   Bitmap result=software;software=null;return result;
  }catch(InterruptedException e){Thread.currentThread().interrupt();Log.w(TAG,"capture interrupted");return null;}
   catch(Throwable e){Log.w(TAG,"capture rejected "+e);return null;}
  finally{
   if(!dispatched)flight.notDispatched();
   try{ticket.cancel();}
   finally{
    try{if(software!=null)software.recycle();}
    finally{
     try{if(hardware!=null)hardware.recycle();}
     finally{
      try{if(owned!=null)owned.close();}
      finally{java.lang.ref.Reference.reachabilityFence(listener);flight.callerFinished();}
     }
    }
   }
  }
 }
}

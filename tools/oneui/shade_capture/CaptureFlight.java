package m30s;
import java.util.concurrent.atomic.AtomicBoolean;
public final class CaptureFlight {
 private final AtomicBoolean gate,callerDone=new AtomicBoolean(),producerDone=new AtomicBoolean(),callbackDone=new AtomicBoolean(),released=new AtomicBoolean();
 private final Runnable onRelease;
 public CaptureFlight(AtomicBoolean g){this(g,()->{});}
 public CaptureFlight(AtomicBoolean g,Runnable cleanup){gate=g;onRelease=cleanup;}
 public void callerFinished(){callerDone.set(true);release();}
 // This event means dispatch returned, not that the asynchronous capture ended.
 public void producerFinished(){producerDone.set(true);release();}
 public void callbackFinished(){callbackDone.set(true);release();}
 // Safe only when no dispatch was submitted; remote exceptions are uncertain.
 public void notDispatched(){callbackDone.set(true);producerFinished();}
 private void release(){
  if(callerDone.get() && producerDone.get() && callbackDone.get() && released.compareAndSet(false,true)){
   try{onRelease.run();}finally{gate.set(false);}
  }
 }
}

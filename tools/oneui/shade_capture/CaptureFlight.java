package m30s;
import java.util.concurrent.atomic.AtomicBoolean;
public final class CaptureFlight {
 private final AtomicBoolean gate,callerDone=new AtomicBoolean(),producerDone=new AtomicBoolean(),released=new AtomicBoolean();
 public CaptureFlight(AtomicBoolean g){gate=g;}
 public void callerFinished(){callerDone.set(true);release();}
 public void producerFinished(){producerDone.set(true);release();}
 private void release(){if(callerDone.get() && producerDone.get() && released.compareAndSet(false,true))gate.set(false);}
}

package m30s;
import java.util.concurrent.atomic.AtomicBoolean;
public final class TestCaptureFlight {
 static void require(boolean b,String msg){if(!b)throw new AssertionError(msg);}
 public static void main(String[] args)throws Exception {
  AtomicBoolean gate=new AtomicBoolean(true);CaptureFlight f=new CaptureFlight(gate);
  f.callerFinished();require(gate.get(),"producer still running but gate opened");
  f.producerFinished();require(!gate.get(),"completed flight did not release gate");
  require(gate.compareAndSet(false,true),"new flight did not acquire gate");
  f.callerFinished();f.producerFinished();require(gate.get(),"old completion released a new flight");
  AtomicBoolean reverse=new AtomicBoolean(true);CaptureFlight g=new CaptureFlight(reverse);
  g.producerFinished();require(reverse.get(),"caller still active but gate opened");g.callerFinished();require(!reverse.get(),"reverse completion did not release");
  for(int i=0;i<100;i++){
   AtomicBoolean racing=new AtomicBoolean(true);CaptureFlight r=new CaptureFlight(racing);
   Thread a=new Thread(r::callerFinished),b=new Thread(r::producerFinished);a.start();b.start();a.join();b.join();
   require(!racing.get(),"concurrent completion leaked gate");racing.set(true);r.callerFinished();r.producerFinished();require(racing.get(),"late completion corrupted next flight");
  }
  System.out.println("CAPTURE_FLIGHT_PASS ordering/late-completion/100 concurrent cases");
 }
}

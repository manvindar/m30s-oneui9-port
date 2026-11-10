package m30s;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
public final class TestCaptureFlight {
 static void require(boolean b,String msg){if(!b)throw new AssertionError(msg);}
 static void finish(CaptureFlight flight,int event){
  if(event==0)flight.callerFinished();else if(event==1)flight.producerFinished();else flight.callbackFinished();
 }
 public static void main(String[] args)throws Exception {
  int[][] orders={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
  for(int[] order:orders){
   AtomicBoolean gate=new AtomicBoolean(true);AtomicInteger cleaned=new AtomicInteger();
   CaptureFlight flight=new CaptureFlight(gate,cleaned::incrementAndGet);
   for(int i=0;i<3;i++){
    finish(flight,order[i]);require(gate.get()==(i<2),"gate must wait for caller, dispatch AND callback");
    require(cleaned.get()==(i<2?0:1),"listener lease retired at wrong boundary");
   }
   require(gate.compareAndSet(false,true),"new flight could not acquire gate");
   for(int event:order)finish(flight,event);
   require(gate.get() && cleaned.get()==1,"late old completion corrupted new flight or retired lease twice");
  }
  for(int i=0;i<100;i++){
   AtomicBoolean gate=new AtomicBoolean(true);AtomicInteger cleaned=new AtomicInteger();
   CaptureFlight flight=new CaptureFlight(gate,cleaned::incrementAndGet);
   Thread caller=new Thread(flight::callerFinished),dispatch=new Thread(flight::producerFinished),callback=new Thread(flight::callbackFinished);
   caller.start();dispatch.start();callback.start();caller.join();dispatch.join();callback.join();
   require(!gate.get() && cleaned.get()==1,"concurrent completion leaked gate/lease");
   gate.set(true);flight.callerFinished();flight.producerFinished();flight.callbackFinished();
   require(gate.get() && cleaned.get()==1,"old completion corrupted next flight");
  }
  System.out.println("CAPTURE_FLIGHT_PASS six terminal orderings, late events, 100 concurrent three-event cases");
 }
}

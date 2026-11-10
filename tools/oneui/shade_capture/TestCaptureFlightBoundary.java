package m30s;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/** Regression: returning from dispatch does not finish an asynchronous capture. */
public final class TestCaptureFlightBoundary {
 static final class Resource implements AutoCloseable {
  int closes; public void close(){closes++;}
 }
 static void require(boolean value,String message){if(!value)throw new AssertionError(message);}
 static void timeoutThenLateCallback()throws Exception {
  AtomicBoolean gate=new AtomicBoolean(true);AtomicInteger retired=new AtomicInteger();
  CaptureFlight flight=new CaptureFlight(gate,retired::incrementAndGet);
  CaptureTicket<Resource> ticket=new CaptureTicket<>();
  flight.producerFinished(); // Binder method returns before its callback.
  require(ticket.await(0)==null,"Expected timeout without callback");
  flight.callerFinished();
  require(gate.get() && retired.get()==0,"Dispatch return + caller timeout reopened gate before callback");
  Resource late=new Resource();
  try{ticket.complete(late,0);}finally{flight.callbackFinished();}
  require(late.closes==1,"Timed-out capture leaked its late result");
  require(!gate.get() && retired.get()==1,"Terminal late callback failed to retire capture");
  gate.set(true);flight.callbackFinished();
  require(gate.get() && retired.get()==1,"Duplicate old callback corrupted next flight");
 }
 static void neverCallback()throws Exception {
  AtomicBoolean gate=new AtomicBoolean(true);AtomicInteger retired=new AtomicInteger();
  CaptureFlight flight=new CaptureFlight(gate,retired::incrementAndGet);
  CaptureTicket<Resource> ticket=new CaptureTicket<>();
  flight.producerFinished();require(ticket.await(0)==null,"Missing callback did not time out");flight.callerFinished();
  for(int i=0;i<100;i++)require(!gate.compareAndSet(false,true),"Missing callback admitted a queued retry");
  require(retired.get()==0,"Missing callback lost its listener lease");
 }
 static void callbackBeforeDispatchReturn()throws Exception {
  AtomicBoolean gate=new AtomicBoolean(true);CaptureFlight flight=new CaptureFlight(gate);
  CaptureTicket<Resource> ticket=new CaptureTicket<>();Resource resource=new Resource();
  try{ticket.complete(resource,0);}finally{flight.callbackFinished();}
  require(ticket.await(0)==resource,"Successful callback lost buffer ownership");resource.close();flight.callerFinished();
  require(gate.get(),"Active dispatch reopened gate after early callback");flight.producerFinished();
  require(!gate.get() && resource.closes==1,"Early-callback capture did not retire exactly once");
 }
 static void callbackError()throws Exception {
  AtomicBoolean gate=new AtomicBoolean(true);CaptureFlight flight=new CaptureFlight(gate);
  CaptureTicket<Resource> ticket=new CaptureTicket<>();Resource failed=new Resource();
  try{ticket.complete(failed,7);}finally{flight.callbackFinished();}
  require(ticket.await(0)==null && failed.closes==1,"Error callback leaked buffer");
  flight.producerFinished();flight.callerFinished();require(!gate.get(),"Error callback did not finish capture");
 }
 static void noDispatch(){
  AtomicBoolean gate=new AtomicBoolean(true);AtomicInteger retired=new AtomicInteger();
  CaptureFlight flight=new CaptureFlight(gate,retired::incrementAndGet);
  flight.notDispatched();require(gate.get(),"Pre-dispatch rejection retired before caller cleanup");flight.callerFinished();
  require(!gate.get() && retired.get()==1,"Pre-dispatch rejection leaked gate/lease");
 }
 public static void main(String[] args)throws Exception {
  timeoutThenLateCallback();neverCallback();callbackBeforeDispatchReturn();callbackError();noDispatch();
  System.out.println("CAPTURE_FLIGHT_BOUNDARY_PASS timeout/late, never-callback, early-callback, error, no-dispatch");
 }
}

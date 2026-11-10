package m30s;
public final class TestCaptureTicket {
 static final class Resource implements AutoCloseable {
  int closes=0; public void close(){closes++;}
 }
 static void require(boolean p,String s){if(!p)throw new AssertionError(s);}
 public static void main(String[] args)throws Exception {
  CaptureTicket<Resource> good=new CaptureTicket<>();Resource first=new Resource();
  good.complete(first,0);require(good.await(0)==first,"successful result must transfer ownership");
  require(first.closes==0,"result closed before consumer");first.close();
  Resource late=new Resource();good.complete(late,0);require(late.closes==1,"late result leaked");
  CaptureTicket<Resource> timeout=new CaptureTicket<>();require(timeout.await(0)==null,"timeout returned value");
  Resource afterTimeout=new Resource();timeout.complete(afterTimeout,0);require(afterTimeout.closes==1,"callback after timeout leaked");
  CaptureTicket<Resource> error=new CaptureTicket<>();Resource failed=new Resource();error.complete(failed,7);
  require(error.await(0)==null && failed.closes==1,"error result not closed");
  CaptureTicket<Resource> duplicate=new CaptureTicket<>();Resource a=new Resource(),b=new Resource();
  duplicate.complete(a,0);duplicate.complete(a,0);duplicate.complete(b,0);
  require(a.closes==0 && b.closes==1 && duplicate.await(0)==a,"duplicate ownership corrupted");a.close();
  CaptureTicket<Resource> cancelled=new CaptureTicket<>();Resource c=new Resource();cancelled.complete(c,0);cancelled.cancel();
  require(c.closes==1 && cancelled.await(0)==null,"cancellation leaked stored result");
  CaptureTicket<Resource> waiting=new CaptureTicket<>();Resource d=new Resource();waiting.cancel();waiting.complete(d,0);
  require(d.closes==1,"cancel-before-callback leaked");
  CaptureTicket<Resource> interrupted=new CaptureTicket<>();Thread.currentThread().interrupt();
  boolean thrown=false;try{interrupted.await(1000);}catch(InterruptedException e){thrown=true;}finally{interrupted.cancel();Thread.interrupted();}
  require(thrown,"interruption not propagated");Resource e=new Resource();interrupted.complete(e,0);require(e.closes==1,"interrupted callback leaked");
  System.out.println("CAPTURE_TICKET_PASS 7 lifecycle cases");
 }
}

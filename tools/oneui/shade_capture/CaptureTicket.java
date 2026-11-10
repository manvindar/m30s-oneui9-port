package m30s;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** One capture result transfers to one consumer; late results are closed. */
public final class CaptureTicket<T extends AutoCloseable> {
 private final CountDownLatch ready=new CountDownLatch(1);
 private T result,accepted;
 private boolean completed,closed;
 private static void close(AutoCloseable r){if(r!=null)try{r.close();}catch(Exception ignored){}}
 public synchronized void complete(T incoming,int status){
  if(incoming!=null && incoming==accepted)return; // Do not close a borrowed duplicate.
  if(closed || completed){close(incoming);return;}
  completed=true;
  if(status==0 && incoming!=null){result=incoming;accepted=incoming;}else close(incoming);
  ready.countDown();
 }
 public T await(long timeoutMs)throws InterruptedException {
  boolean delivered=ready.await(timeoutMs,TimeUnit.MILLISECONDS);
  synchronized(this){
   if(!delivered || closed){close(result);result=null;closed=true;return null;}
   T owned=result;result=null;closed=true;return owned;
  }
 }
 public synchronized void cancel(){
  close(result);result=null;closed=true;ready.countDown();
 }
}

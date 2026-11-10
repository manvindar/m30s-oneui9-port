package m30s;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.JobImpl;

/** Owns only tint work. Never cancels the donor lifecycle scope. */
public final class TintLifetime<T> {
 private static final class OwnedJob extends JobImpl {
  OwnedJob(Job parent){super(parent);}
  @Override public boolean childCancelled(Throwable failure){
   if(failure instanceof java.util.concurrent.CancellationException)return true;
   // A tint collector fault retires tint only; never fail the donor parent Job.
   cancel(null);return false;
  }
 }
 public static final class Lease<T> {
  public final JobImpl job;
  public final CoroutineScope scope;
  private T value;
  private Lease(T value,CoroutineScope parent){
   this.value=value;
   Job parentJob=parent.getCoroutineContext().get(Job.Key);
   if(parentJob==null)throw new IllegalArgumentException("Lifecycle Job required");
   job=new OwnedJob(parentJob);
   scope=CoroutineScopeKt.CoroutineScope(parent.getCoroutineContext().plus(job));
  }
 }
 private final Runnable fallback;
 private Lease<T> current;
 public TintLifetime(Runnable fallback){if(fallback==null)throw new IllegalArgumentException("Fallback required");this.fallback=fallback;}
 public synchronized Lease<T> begin(T value,CoroutineScope parent){
  if(value==null || parent==null)throw new IllegalArgumentException("Live context and lifecycle required");
  retire();fallback.run();
  final Lease<T> lease=new Lease<T>(value,parent);
  current=lease;
  lease.job.invokeOnCompletion(true,true,new Function1<Throwable,Unit>(){
   public Unit invoke(Throwable failure){retire(lease);return Unit.INSTANCE;}
  });
  if(!lease.job.isActive())retire(lease);
  return lease;
 }
 /** Each callback carries its exact lease; a prior attachment cannot publish. */
 public synchronized boolean apply(Lease<T> lease,Function1<T,Unit> action){
  if(lease==null || current!=lease || lease.value==null || !lease.job.isActive())return false;
  action.invoke(lease.value);return true;
 }
 public synchronized void retire(){if(current!=null)retire(current);}
 private synchronized void retire(Lease<T> lease){
  if(current!=lease)return;
  current=null;lease.value=null;fallback.run();lease.job.cancel(null);
 }
}

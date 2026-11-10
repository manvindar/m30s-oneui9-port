package m30s;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.*;
/** Runs the production lifetime against real JVM coroutine Jobs, not scheduler stubs. */
public final class TestTintLifetime {
 static int assertions;
 static void check(boolean v,String message){assertions++;if(!v)throw new AssertionError(message);}
 static Object held(TintLifetime.Lease<?> lease) throws Exception {java.lang.reflect.Field value=TintLifetime.Lease.class.getDeclaredField("value");value.setAccessible(true);return value.get(lease);}
 public static void main(String[] args) throws Exception {
  final int[] resets={0},updates={0};
  TintLifetime<Object> owner=new TintLifetime<Object>(new Runnable(){public void run(){resets[0]++;}});
  JobImpl parent=new JobImpl(null);CoroutineScope scope=CoroutineScopeKt.CoroutineScope(parent);
  Object context=new Object();TintLifetime.Lease<Object> old=owner.begin(context,scope);
  check(old.job.isActive(),"new collector job active");
  Function1<Object,Unit> update=new Function1<Object,Unit>(){public Unit invoke(Object c){updates[0]++;return Unit.INSTANCE;}};
  check(owner.apply(old,update),"active owner can publish");
  owner.retire();owner.retire();check(old.job.isCancelled(),"retirement cancels owned child");
  check(parent.isActive(),"retirement never cancels donor parent");
  check(!owner.apply(old,update),"retired generation cannot publish");
  check(held(old)==null,"retirement clears actual view context");
  int bound=updates[0];
  for(int i=0;i<250;i++){
   TintLifetime.Lease<Object> current=owner.begin(new Object(),scope);
   check(!owner.apply(old,update),"replacement rejects prior generation");
   check(owner.apply(current,update),"fresh active generation publishes");
   owner.retire();check(held(current)==null&&current.job.isCancelled(),"recreation retires context/job");
   check(!owner.apply(current,update),"detached prior owner receives no updates");old=current;
  }
  check(updates[0]==bound+250,"one accepted publication per recreation");
  TintLifetime.Lease<Object> first=owner.begin(new Object(),scope);
  TintLifetime.Lease<Object> second=owner.begin(new Object(),scope);
  check(held(first)==null&&first.job.isCancelled(),"begin replaces prior owner");
  check(!owner.apply(first,update),"late old cancellation/publication cannot affect new owner");
  check(owner.apply(second,update),"new owner remains usable");
  parent.cancel(null);check(held(second)==null&&second.job.isCancelled(),"donor lifecycle cancellation clears context");
  check(!owner.apply(second,update),"cancelled owner publication rejected");
  int afterCancel=updates[0];TintLifetime.Lease<Object> dead=owner.begin(new Object(),scope);
  check(held(dead)==null&&dead.job.isCancelled(),"already cancelled parent never retains view");
  check(!owner.apply(dead,update)&&updates[0]==afterCancel,"dead parent stays fallback");
  check(resets[0]>=254,"retire/rebind requests fresh fallback");
  check(!owner.apply(null,update),"missing generation rejected");
  JobImpl healthy=new JobImpl(null);
  TintLifetime.Lease<Object> failing=owner.begin(new Object(),CoroutineScopeKt.CoroutineScope(healthy));
  failing.job.childCancelled(new IllegalStateException("collector failure"));
  check(healthy.isActive(),"tint collector failure must not cancel donor lifecycle");
  check(held(failing)==null&&!owner.apply(failing,update),"collector failure retires context and publication");
  System.out.println("PASS "+assertions+" production lifetime assertions using real JVM coroutine Jobs; not Android lifecycle/scheduler proof");
 }
}

package m30s;
import java.util.ArrayDeque;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function3;
import kotlin.jvm.functions.Function2;
import kotlinx.coroutines.channels.BufferOverflow;
import kotlinx.coroutines.*;
import kotlinx.coroutines.flow.*;
/** Host diagnostic only. Real coroutine engine with an explicitly queued dispatcher.
 * This reproduces admission limits; it is not candidate code or Android execution.
 */
public final class TestCoroutineAdmission {
 static int assertions;
 static void check(boolean value,String message){assertions++;if(!value)throw new AssertionError(message);}
 static void same(float got,float want,String message){check(Float.floatToIntBits(got)==Float.floatToIntBits(want),message+" got="+got);}
 static final class Queue extends CoroutineDispatcher {
  final ArrayDeque<Runnable> pending=new ArrayDeque<Runnable>();
  public void dispatch(CoroutineContext context,Runnable task){pending.addLast(task);}
  void drain(){int limit=10000;while(!pending.isEmpty()){check(--limit>0,"bounded scheduler drain");pending.removeFirst().run();}}
 }
 static final class Config {
  final int uiMode,themeSeq,assetsSeq;
  Config(int theme){uiMode=17;themeSeq=theme;assetsSeq=5;}
  public boolean equals(Object value){if(!(value instanceof Config))return false;Config c=(Config)value;return c.uiMode==uiMode&&c.themeSeq==themeSeq&&c.assetsSeq==assetsSeq;}
  public int hashCode(){return uiMode*31+themeSeq*17+assetsSeq;}
 }
 static final class Step {
  final String ownerName,from,to,state;final float value;
  Step(String owner,String from,String to,String state,float value){ownerName=owner;this.from=from;this.to=to;this.state=state;this.value=value;}
  public boolean equals(Object other){if(!(other instanceof Step))return false;Step s=(Step)other;return ownerName.equals(s.ownerName)&&from.equals(s.from)&&to.equals(s.to)&&state.equals(s.state)&&Float.floatToIntBits(value)==Float.floatToIntBits(s.value);}
  public int hashCode(){return ownerName.hashCode()+from.hashCode()+to.hashCode()+state.hashCode()+Float.floatToIntBits(value);}
 }
 public static void main(String[] args){
  final Queue queue=new Queue();JobImpl parent=new JobImpl(null);
  CoroutineScope scope=CoroutineScopeKt.CoroutineScope(parent.plus(queue));
  MutableStateFlow<Float> common=StateFlowKt.MutableStateFlow(.95f);
  MutableStateFlow<Boolean> excluded=StateFlowKt.MutableStateFlow(false);
  final int[] evaluations={0};
  Flow<Float> combined=FlowKt.combine(common,excluded,new Function3<Float,Boolean,Continuation<? super Float>,Object>(){
   public Object invoke(Float alpha,Boolean guard,Continuation<? super Float> ignored){evaluations[0]++;return guard?alpha:Float.valueOf(.3f);}
  });
  StateFlow<Float> result=FlowKt.stateIn(combined,scope,SharingStarted.Companion.getEagerly(),.95f);
  same(result.getValue(),.95f,"eager startup still has delayed fallback before queued collection");
  queue.drain();same(result.getValue(),.3f,"normal after observed initialization");
  excluded.setValue(true);queue.drain();same(result.getValue(),.95f,"observed exclusion restores fallback");
  excluded.setValue(false);queue.drain();same(result.getValue(),.3f,"observed eligible restoration");
  int before=evaluations[0];excluded.setValue(true);excluded.setValue(false);queue.drain();
  check(evaluations[0]==before,"changed-and-restored StateFlow can erase exclusion history");
  same(result.getValue(),.3f,"equal current snapshots do not certify no intervening exclusion");
  System.out.println("observed exclusion then restoration: fallback0.95 -> normal0.3; unobserved true->false pair: zero evaluations");
  // Configuration tuple change and return also cannot supply a generation token.
  MutableStateFlow<Config> configuration=StateFlowKt.MutableStateFlow(new Config(1));
  final int[] configEvaluations={0};
  Flow<Float> configured=FlowKt.combine(common,configuration,new Function3<Float,Config,Continuation<? super Float>,Object>(){
   public Object invoke(Float alpha,Config c,Continuation<? super Float> ignored){configEvaluations[0]++;return c.themeSeq==1?Float.valueOf(.3f):alpha;}
  });
  StateFlow<Float> configOutput=FlowKt.stateIn(configured,scope,SharingStarted.Companion.getEagerly(),.95f);
  same(configOutput.getValue(),.95f,"fresh config collector starts fallback");queue.drain();
  before=configEvaluations[0];configuration.setValue(new Config(2));configuration.setValue(new Config(1));queue.drain();
  check(configEvaluations[0]==before,"equal configuration snapshots erase changed-and-restored theme history");
  configuration.setValue(new Config(2));queue.drain();same(configOutput.getValue(),.95f,"observed changed config falls back");
  configuration.setValue(new Config(1));queue.drain();same(configOutput.getValue(),.3f,"observed restored config recomputes");
  System.out.println("configuration themeSeq1->2->1 before collection: zero evaluations; delivered change: fallback0.95");
  // Mirror donor transition streams: replay2/extra20/drop-oldest, separate eager derived states.
  MutableSharedFlow<Step> events=SharedFlowKt.MutableSharedFlow(2,20,BufferOverflow.DROP_OLDEST);
  Step settled=new Step("FromLockscreenTransitionInteractor","LOCKSCREEN","GONE","FINISHED",1f);
  check(events.tryEmit(settled),"initial settled event retained");
  StateFlow<Step> transition=FlowKt.stateIn(events,scope,SharingStarted.Companion.getEagerly(),new Step("","OFF","OFF","FINISHED",1f));
  Flow<String> currentFlow=FlowKt.map(events,new Function2<Step,Continuation<? super String>,Object>(){public Object invoke(Step step,Continuation<? super String> ignored){return step.state.equals("FINISHED")?step.to:step.from;}});
  Flow<Step> finishes=FlowKt.filter(events,new Function2<Step,Continuation<? super Boolean>,Object>(){public Object invoke(Step step,Continuation<? super Boolean> ignored){return step.state.equals("FINISHED");}});
  Flow<String> finishedFlow=FlowKt.map(finishes,new Function2<Step,Continuation<? super String>,Object>(){public Object invoke(Step step,Continuation<? super String> ignored){return step.to;}});
  StateFlow<String> current=FlowKt.stateIn(currentFlow,scope,SharingStarted.Companion.getEagerly(),"OFF");
  StateFlow<String> finished=FlowKt.stateIn(finishedFlow,scope,SharingStarted.Companion.getEagerly(),"OFF");
  queue.drain();check(current.getValue().equals("GONE")&&finished.getValue().equals("GONE"),"settled own state delivered");
  Step start=new Step("FromGoneTransitionInteractor","GONE","LOCKSCREEN","STARTED",0f);
  check(events.tryEmit(start),"keyguard start queued");Step rawLastStep=start;
  check(transition.getValue()==settled&&current.getValue().equals("GONE")&&finished.getValue().equals("GONE"),"all derived snapshots can remain old after repository publication");
  check(rawLastStep!=transition.getValue()&&!rawLastStep.ownerName.equals(transition.getValue().ownerName),"raw producer owner differs while cached guard snapshots still match");
  queue.drain();check(transition.getValue()==start&&transition.getValue().from.equals("GONE")&&transition.getValue().to.equals("LOCKSCREEN"),"delivered start exposes from/to/owner");
  check(current.getValue().equals("GONE")&&finished.getValue().equals("GONE"),"current and finished GONE alone do not reject STARTED exit");
  System.out.println("keyguard STARTED published before queue drain: cached FINISHED/GONE/GONE still match; after delivery transition STARTED rejects");
  // Standard stateIn retains its last value after cancellation: explicit owner reset is necessary.
  parent.cancel(null);queue.drain();same(result.getValue(),.3f,"cancelled stateIn retains last normal value");
  int detached=evaluations[0];excluded.setValue(true);queue.drain();
  check(evaluations[0]==detached,"cancelled collector receives no further updates");
  JobImpl reboundJob=new JobImpl(null);CoroutineScope reboundScope=CoroutineScopeKt.CoroutineScope(reboundJob.plus(queue));
  StateFlow<Float> rebound=FlowKt.stateIn(combined,reboundScope,SharingStarted.Companion.getEagerly(),.95f);
  same(rebound.getValue(),.95f,"reattach is fresh fallback before producer delivery");queue.drain();same(rebound.getValue(),.95f,"reattach current exclusion stays fallback");
  same(result.getValue(),.3f,"fresh attachment does not update retired output");
  reboundJob.cancel(null);reboundJob.cancel(null);queue.drain();
  System.out.println("cancelled standalone stateIn keeps cached0.3; fresh reattach fallback0.95; explicit owner reset required");
  System.out.println("PASS "+assertions+" real-coroutine admission-limit checks; desktop library/queued dispatcher, not donor/Android proof");
 }
}

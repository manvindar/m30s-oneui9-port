package m30s;
import android.content.Context;
import android.content.res.Configuration;
import kotlin.Triple;
import kotlinx.coroutines.flow.*;
import com.android.systemui.power.shared.model.*;
import com.android.systemui.deviceentry.shared.model.DeviceUnlockStatus;
import com.android.systemui.keyguard.shared.model.*;
import com.android.systemui.util.SecQsUiDisplayModeInteractor.UiDisplayMode;

/** Test-only JVM boundary types are supplied by the host runner. */
public final class TestNormalPanelTint {
 static int assertions;
 static void check(boolean ok,String message){assertions++;if(!ok)throw new AssertionError(message);}
 static void same(float actual,float expected,String message){check(Float.floatToIntBits(actual)==Float.floatToIntBits(expected),message+" actual="+actual+" expected="+expected);}
 static final class F {
  Object[] values=new Object[]{.95f,false,false,true,new Triple<Integer,Integer,Integer>(17,1,5),false,false,false,false,false,new WakefulnessModel(WakefulnessState.AWAKE),true,new DeviceUnlockStatus(true),KeyguardState.GONE,KeyguardState.GONE,false,false,false,UiDisplayMode.NORMAL,new TransitionStep(KeyguardState.GONE,TransitionState.FINISHED,1f)};
  MutableStateFlow<Object>[] live=new MutableStateFlow[20];
  Flow<?>[] flows=new Flow[20];
  Context custom=new Context(),tint=new Context();
  F(){for(int i=0;i<20;i++){live[i]=new MutableStateFlow<Object>(values[i]);flows[i]=live[i];}}
  void set(int index,Object value){values[index]=value;live[index].setValue(value);}
  Float choose(){return NormalPanelTint.evaluate(values.clone(),flows,custom,tint);}
  kotlinx.coroutines.JobImpl parent=new kotlinx.coroutines.JobImpl(null);
  kotlinx.coroutines.CoroutineScope scope=kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(parent);
  ReadonlyStateFlow<Float> create(){NormalPanelTint.Owner owner=NormalPanelTint.create(flows,custom);same(owner.getOutput().getValue(),.95f,"startup fallback before attachment");owner.begin(scope,tint);return owner.getOutput();}
 }
 public static void main(String[] args) throws Exception {
  F f=new F();same(f.choose(),.3f,"opaque themed normal tint");
  check(f.custom.color==0xffe9dfcd&&f.tint.color==0xffe9dfcd,"RGB must not be written");
  int[] guards={1,2,3,5,6,7,8,9,11,15,16,17};
  // Every guard combination and every resource alpha; independent truth table.
  for(int bits=0;bits<(1<<guards.length);bits++){
   for(int i=0;i<guards.length;i++){int g=guards[i];boolean eligibleValue=g==3||g==11;f.set(g,((bits>>i)&1)==0?eligibleValue:!eligibleValue);}
   for(int alpha=0;alpha<256;alpha++){
    int color=(alpha<<24)|0xe9dfcd;f.custom.color=color;f.tint.color=color;
    float common=alpha==255?.95f:alpha/255f;f.set(0,common);
    same(f.choose(),bits==0&&alpha==255?.3f:common,"guards/alpha "+bits+"/"+alpha);
   }
  }
  f=new F();
  for(int i=1;i<20;i++){
   Object original=f.values[i];f.set(i,null);same(f.choose(),.95f,"unknown slot "+i);f.set(i,original);
   Object[] stale=f.values.clone();Object changed=original instanceof Boolean?!((Boolean)original):null;
   f.live[i].setValue(changed);same(NormalPanelTint.evaluate(stale,f.flows,f.custom,f.tint),.95f,"stale slot "+i);f.live[i].setValue(original);
  }
  for(WakefulnessState state:WakefulnessState.values()){
   f.set(10,new WakefulnessModel(state));same(f.choose(),state==WakefulnessState.AWAKE?.3f:.95f,"settled wakefulness "+state);
  }
  f.set(10,new WakefulnessModel(WakefulnessState.AWAKE));
  for(UiDisplayMode mode:UiDisplayMode.values()){
   f.set(18,mode);same(f.choose(),mode==UiDisplayMode.NORMAL?.3f:.95f,"display mode "+mode);
  }
  f.set(18,UiDisplayMode.NORMAL);
  f.set(12,new DeviceUnlockStatus(false));same(f.choose(),.95f,"device locked");f.set(12,new DeviceUnlockStatus(true));
  for(KeyguardState state:KeyguardState.values()){
   f.set(13,state);same(f.choose(),state==KeyguardState.GONE?.3f:.95f,"current keyguard "+state);
   f.set(13,KeyguardState.GONE);f.set(14,state);same(f.choose(),state==KeyguardState.GONE?.3f:.95f,"finished keyguard "+state);f.set(14,KeyguardState.GONE);
  }
  for(TransitionState state:TransitionState.values()){
   f.set(19,new TransitionStep(KeyguardState.GONE,state,1f));same(f.choose(),state==TransitionState.FINISHED?.3f:.95f,"terminal keyguard transition "+state);
  }
  f.set(19,new TransitionStep(KeyguardState.GONE,TransitionState.FINISHED,.5f));same(f.choose(),.95f,"incomplete finished fraction");
  f.set(19,new TransitionStep(KeyguardState.LOCKSCREEN,TransitionState.FINISHED,1f));same(f.choose(),.95f,"finished into lockscreen");
  f.set(19,new TransitionStep(KeyguardState.GONE,TransitionState.FINISHED,Float.NaN));same(f.choose(),.95f,"invalid finished fraction");
  f.set(19,new TransitionStep(KeyguardState.GONE,TransitionState.FINISHED,1f));
  f.set(4,new Triple<Integer,Integer,Integer>(33,1,5));f.custom.configuration.uiMode=33;f.tint.configuration.uiMode=33;same(f.choose(),.95f,"night ignored even intentional designer theme");
  f.set(4,new Triple<Integer,Integer,Integer>(17,1,5));f.custom.configuration.uiMode=17;f.tint.configuration.uiMode=17;
  f.tint.configuration.themeSeq=2;same(f.choose(),.95f,"theme sequence, not orientation, must match tuple");f.tint.configuration.themeSeq=1;
  f.custom.configuration.orientation=2;f.tint.configuration.orientation=2;same(f.choose(),.3f,"orientation is not tuple second member");f.custom.configuration.orientation=1;f.tint.configuration.orientation=1;
  f.tint.color=0xff112233;same(f.choose(),.95f,"different resource contexts must fall back");f.tint.color=f.custom.color;
  f.tint.configuration.assetsSeq=6;same(f.choose(),.95f,"context/config mismatch");f.tint.configuration.assetsSeq=5;
  f.custom.failColor=true;same(f.choose(),.95f,"resource failure retains common");f.custom.failColor=false;
  f.tint.onRead=new Runnable(){public void run(){}};
  final F changing=f;f.custom.onRead=new Runnable(){public void run(){changing.live[5].setValue(true);}};
  same(f.choose(),.95f,"bouncer changes during resource access");f.custom.onRead=null;f.live[5].setValue(false);
  f.tint.onRead=new Runnable(){public void run(){changing.tint.configuration.assetsSeq++;}};
  same(f.choose(),.95f,"configuration changes during resource access");f.tint.onRead=null;f.tint.configuration.assetsSeq=5;
  // Actual production create/group wiring with deterministic test-only flow scheduler.
  f=new F();ReadonlyStateFlow<Float> result=f.create();same(result.getValue(),.3f,"initial eligible reactive evaluation");
  f.set(5,true);same(result.getValue(),.95f,"bouncer enter restores common");f.set(5,false);same(result.getValue(),.3f,"bouncer exit recomputes");
  f.set(1,true);same(result.getValue(),.95f,"reduced enter");f.set(1,false);same(result.getValue(),.3f,"reduced exit");
  f.set(2,true);same(result.getValue(),.95f,"minimal battery enter");f.set(2,false);same(result.getValue(),.3f,"minimal battery exit");
  f.custom.color=0x80e9dfcd;f.tint.color=f.custom.color;f.set(0,128/255f);same(result.getValue(),128/255f,"partial alpha reactive");
  f.custom.color=0xffe9dfcd;f.tint.color=f.custom.color;f.set(0,.95f);same(result.getValue(),.3f,"opaque restore");
  f.set(19,new TransitionStep(KeyguardState.LOCKSCREEN,TransitionState.STARTED,0f));same(result.getValue(),.95f,"transition starts");f.set(19,new TransitionStep(KeyguardState.GONE,TransitionState.FINISHED,1f));same(result.getValue(),.3f,"transition ends");
  check(f.live[0].getValue().equals(.95f),"shared alpha never changed");
  Flow<?>[] external=f.flows.clone();NormalPanelTint.Owner arrayOwner=NormalPanelTint.create(external,f.custom);arrayOwner.begin(f.scope,f.tint);ReadonlyStateFlow<Float> owned=arrayOwner.getOutput();external[0]=null;f.set(5,true);same(owned.getValue(),.95f,"create owns array snapshot");
  // Production owner wiring with cancellable test-only flow collection.
  F cycle=new F();NormalPanelTint.Owner managed=NormalPanelTint.create(cycle.flows,cycle.custom);
  same(managed.getOutput().getValue(),.95f,"new model stays fallback until attached");
  for(int turn=0;turn<100;turn++){
   kotlinx.coroutines.JobImpl attached=new kotlinx.coroutines.JobImpl(null);
   managed.begin(kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(attached),cycle.tint);
   same(managed.getOutput().getValue(),.3f,"fresh attachment eligible");
   for(int i=0;i<20;i++)check(cycle.live[i].observerCount()==1,"one subscription per guard after rebind");
   cycle.set(5,true);same(managed.getOutput().getValue(),.95f,"active bouncer guard");cycle.set(5,false);
   attached.cancel(null);same(managed.getOutput().getValue(),.95f,"detach resets common");
   for(int i=0;i<20;i++)check(cycle.live[i].observerCount()==0,"retired guard unsubscribed");
   cycle.set(5,true);cycle.set(5,false);same(managed.getOutput().getValue(),.95f,"retired model no updates");
  }
  kotlinx.coroutines.JobImpl oldParent=new kotlinx.coroutines.JobImpl(null),newParent=new kotlinx.coroutines.JobImpl(null);
  managed.begin(kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(oldParent),cycle.tint);
  managed.begin(kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(newParent),cycle.tint);
  for(int i=0;i<20;i++)check(cycle.live[i].observerCount()==1,"replacement cancels old collector");
  oldParent.cancel(null);same(managed.getOutput().getValue(),.3f,"old callback does not retire replacement");
  newParent.cancel(null);same(managed.getOutput().getValue(),.95f,"replacement retirement restores fallback");
  cycle.set(0,.5f);same(managed.getOutput().getValue(),.95f,"detached output frozen");
  kotlinx.coroutines.JobImpl deadParent=new kotlinx.coroutines.JobImpl(null);deadParent.cancel(null);
  managed.begin(kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(deadParent),cycle.tint);
  same(managed.getOutput().getValue(),.5f,"cancelled rebind fresh common fallback");
  for(int i=0;i<20;i++)check(cycle.live[i].observerCount()==0,"cancelled rebind no subscriptions");
  F during=new F();NormalPanelTint.Owner interrupted=NormalPanelTint.create(during.flows,during.custom);
  final kotlinx.coroutines.JobImpl duringParent=new kotlinx.coroutines.JobImpl(null);
  during.tint.onRead=new Runnable(){public void run(){duringParent.cancel(null);}};
  interrupted.begin(kotlinx.coroutines.CoroutineScopeKt.CoroutineScope(duringParent),during.tint);
  same(interrupted.getOutput().getValue(),.95f,"retirement during resource read must not publish stale low tint");
  for(int i=0;i<20;i++)check(during.live[i].observerCount()==0,"interrupted collection unsubscribed");
  check(args.length==1,"actual donor fixture required");
  int donorCases=0;
  for(String line:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(args[0]))){
   String[] row=line.split(",");F actual=new F();int color=(int)Long.parseLong(row[0],16);
   actual.custom.color=color;actual.tint.color=color;actual.set(0,Float.parseFloat(row[1]));
   actual.set(1,row[2].equals("1"));actual.set(3,row[3].equals("1"));
   actual.set(18,row[4].equals("1")?UiDisplayMode.LARGE:UiDisplayMode.NORMAL);
   same(actual.choose(),Float.parseFloat(row[5]),"actual donor alpha inputs "+line);
   check(actual.live[0].getValue().equals(Float.parseFloat(row[1])),"actual donor shared scalar retained");donorCases++;
  }
  check(donorCases==4096,"complete donor numeric cross-product");
  System.out.println("PASS "+assertions+" exact source assertions; deterministic JVM boundary flow model, not Android runtime");
 }
}

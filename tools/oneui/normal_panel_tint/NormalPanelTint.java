package m30s;

import android.content.Context;
import android.content.res.Configuration;
import kotlin.Triple;
import kotlin.jvm.functions.Function5;
import kotlin.jvm.functions.Function6;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.ReadonlyStateFlow;
import kotlinx.coroutines.flow.SharingStarted;
import com.android.systemui.power.shared.model.WakefulnessModel;
import com.android.systemui.power.shared.model.WakefulnessState;
import com.android.systemui.deviceentry.shared.model.DeviceUnlockStatus;
import com.android.systemui.keyguard.shared.model.KeyguardState;
import com.android.systemui.keyguard.shared.model.TransitionStep;
import com.android.systemui.keyguard.shared.model.TransitionState;
import com.android.systemui.util.SecQsUiDisplayModeInteractor.UiDisplayMode;

/** Host-only source proposal. Its donor ABI wiring must be reviewed before assembly.
 * This tint flow has no capture, setting/theme/resource mutation or auth behavior.
 * Shared common alpha and capture visibility remain outside this class.
 */
public final class NormalPanelTint {
 private static final int BACKGROUND_COLOR=0x7e0607d2;
 private static final float NORMAL_ALPHA=0.3f;
 private NormalPanelTint(){}

 /** Exact slots and donor owner/field descriptors are pinned by the source producer.
  * Four groups of five use only combine/stateIn overloads present in the donor.
  */
 public static ReadonlyStateFlow<Float> create(Flow<?>[] supplied,CoroutineScope scope,
                                              Context customContext,Context tintContext){
  if(supplied==null || supplied.length!=20 || scope==null)throw new IllegalArgumentException("Invalid pinned tint wiring");
  final Flow<?>[] flows=supplied.clone();
  for(int i=0;i<20;i++)if(flows[i]==null || (i!=4 && !(flows[i] instanceof StateFlow)))
   throw new IllegalArgumentException("Missing pinned tint flow "+i);
  final Float initial=common(flows);
  Flow<?>[] groups=new Flow<?>[4];
  for(int i=0;i<4;i++){
   int base=i*5;
   groups[i]=FlowKt.combine(flows[base],flows[base+1],flows[base+2],flows[base+3],flows[base+4],
    new Function6<Object,Object,Object,Object,Object,Object,Object>(){
     public Object invoke(Object a,Object b,Object c,Object d,Object e,Object continuation){return new Object[]{a,b,c,d,e};}
    });
  }
  Flow<?> selected=FlowKt.combine(groups[0],groups[1],groups[2],groups[3],
   new Function5<Object,Object,Object,Object,Object,Object>(){
    public Object invoke(Object a,Object b,Object c,Object d,Object continuation){
     Object[] combined=new Object[20];Object[] batch=new Object[]{a,b,c,d};
     for(int i=0;i<4;i++){
      if(!(batch[i] instanceof Object[]) || ((Object[])batch[i]).length!=5)return common(flows);
      System.arraycopy(batch[i],0,combined,i*5,5);
     }
     return evaluate(combined,flows,customContext,tintContext);
    }
   });
  // Keep guards collecting across tint detach; never replay a stopped normal
  // tint into keyguard/bouncer merely because this consumer was unsubscribed.
  return FlowKt.stateIn(selected,scope,
   SharingStarted.Companion.Eagerly,initial);
 }

 private static Float common(Flow<?>[] flows){
  Object value=((StateFlow<?>)flows[0]).getValue();
  // The pinned donor common flow always emits Float, including its initial value.
  if(!(value instanceof Float))throw new IllegalStateException("Pinned common alpha type changed");
  return (Float)value;
 }
 private static boolean equal(Object a,Object b){return a==b || (a!=null && a.equals(b));}
 private static boolean configMatches(Triple<?,?,?> tuple,Configuration config){
  return Integer.valueOf(config.uiMode).equals(tuple.getFirst())
   && Integer.valueOf(config.themeSeq).equals(tuple.getSecond())
   && Integer.valueOf(config.assetsSeq).equals(tuple.getThird());
 }
 private static boolean statesMatch(Object[] emitted,Flow<?>[] flows){
  for(int i=0;i<20;i++){
   if(flows[i] instanceof StateFlow && !equal(emitted[i],((StateFlow<?>)flows[i]).getValue()))return false;
  }
  return true;
 }
 /** Package visibility lets host tests exercise exactly the production callback.
  * Live-source rechecks reject delayed/coalesced group snapshots. They do not
  * make independent Android flows atomic or establish same-frame rendering.
  */
 static Float evaluate(Object[] values,Flow<?>[] flows,Context customContext,Context tintContext){
  Float fallback=common(flows);
  if(values==null || values.length!=20 || !statesMatch(values,flows))return fallback;
  if(Float.floatToIntBits(fallback)!=Float.floatToIntBits(.95f))return fallback;
  if(!Boolean.FALSE.equals(values[1]) || !Boolean.FALSE.equals(values[2])
    || !Boolean.TRUE.equals(values[3]) || !(values[4] instanceof Triple))return fallback;
  for(int i:new int[]{5,6,7,8,9,15,16,17})if(!Boolean.FALSE.equals(values[i]))return fallback;
  if(!(values[10] instanceof WakefulnessModel)
    || ((WakefulnessModel)values[10]).internalWakefulnessState!=WakefulnessState.AWAKE
    || !Boolean.TRUE.equals(values[11]) || !(values[12] instanceof DeviceUnlockStatus)
    || !((DeviceUnlockStatus)values[12]).isUnlocked
    || values[13]!=KeyguardState.GONE || values[14]!=KeyguardState.GONE
    || values[18]!=UiDisplayMode.NORMAL || ((UiDisplayMode)values[18]).getSupportPopOver()
    || !(values[19] instanceof TransitionStep))return fallback;
  TransitionStep step=(TransitionStep)values[19];
  if(step.transitionState!=TransitionState.FINISHED || step.to!=KeyguardState.GONE || step.value!=1f)return fallback;
  if(customContext==null || tintContext==null)return fallback;
  try{
   Configuration customBefore=new Configuration(customContext.getResources().getConfiguration());
   Configuration tintBefore=new Configuration(tintContext.getResources().getConfiguration());
   Triple<?,?,?> configuration=(Triple<?,?,?>)values[4];
   if(!configMatches(configuration,customBefore) || !configMatches(configuration,tintBefore)
     || (tintBefore.uiMode & 0x20)!=0)return fallback;
   int customColor=customContext.getColor(BACKGROUND_COLOR),tintColor=tintContext.getColor(BACKGROUND_COLOR);
   if(customColor!=tintColor || (tintColor>>>24)!=255)return fallback;
   // Resources and guards can change while getters run. No stale eligibility.
   int customAfter=customContext.getColor(BACKGROUND_COLOR),tintAfter=tintContext.getColor(BACKGROUND_COLOR);
   if(customColor!=customAfter || tintColor!=tintAfter
     || !customBefore.equals(customContext.getResources().getConfiguration())
     || !tintBefore.equals(tintContext.getResources().getConfiguration())
     || !statesMatch(values,flows))return common(flows);
   return Float.valueOf(NORMAL_ALPHA);
  }catch(RuntimeException resourceFailure){return common(flows);}
 }
}

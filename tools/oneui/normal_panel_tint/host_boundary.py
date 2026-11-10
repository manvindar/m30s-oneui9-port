"""Test-only JVM boundary declarations/flow scheduler. Never candidate inputs.

The production helper runs unchanged; Android getters, donor value types and
coroutine collection are host boundaries. This does not execute Android/R8
coroutines or establish runtime initialization, scheduling or appearance.
"""
from pathlib import Path
import re


def write_stubs(output, donor):
    def emit(name, body):
        path=output/(name.replace('.', '/')+'.java');path.parent.mkdir(parents=True,exist_ok=True)
        package, cls=name.rsplit('.',1)
        path.write_text('package '+package+';\n'+body+'\n')
    emit('android.content.res.Configuration', '''public class Configuration {
 public int uiMode=17,themeSeq=1,assetsSeq=5,orientation=1,densityDpi=420;
 public Configuration(){} public Configuration(Configuration c){uiMode=c.uiMode;themeSeq=c.themeSeq;assetsSeq=c.assetsSeq;orientation=c.orientation;densityDpi=c.densityDpi;}
 public boolean equals(Object o){if(!(o instanceof Configuration))return false;Configuration c=(Configuration)o;return uiMode==c.uiMode&&themeSeq==c.themeSeq&&assetsSeq==c.assetsSeq&&orientation==c.orientation&&densityDpi==c.densityDpi;}
}''')
    emit('android.content.res.Resources','''public class Resources {private final android.content.Context context;public Resources(android.content.Context c){context=c;} public Configuration getConfiguration(){return context.configuration;}}''')
    emit('android.content.Context','''public class Context {
 public int color=0xffe9dfcd;public boolean failColor;public Runnable onRead;
 public android.content.res.Configuration configuration=new android.content.res.Configuration();
 private final android.content.res.Resources resources=new android.content.res.Resources(this);
 public android.content.res.Resources getResources(){return resources;}
 public int getColor(int id){if(id!=0x7e0607d2)throw new IllegalArgumentException("wrong resource");if(failColor)throw new IllegalStateException("resource failure");if(onRead!=null)onRead.run();return color;}
}''')
    emit('kotlin.Triple','''public final class Triple<A,B,C>{private final A a;private final B b;private final C c;public Triple(A a,B b,C c){this.a=a;this.b=b;this.c=c;}public A getFirst(){return a;}public B getSecond(){return b;}public C getThird(){return c;}}''')
    emit('kotlin.jvm.functions.Function5','public interface Function5<A,B,C,D,E,R>{R invoke(A a,B b,C c,D d,E e);}')
    emit('kotlin.jvm.functions.Function6','public interface Function6<A,B,C,D,E,F,R>{R invoke(A a,B b,C c,D d,E e,F f);}')
    emit('kotlin.Unit','public final class Unit{public static final Unit INSTANCE=new Unit();}')
    emit('kotlin.jvm.functions.Function1','public interface Function1<A,R>{R invoke(A a);}')
    emit('kotlin.coroutines.CoroutineContext','''public interface CoroutineContext {
 interface Key<E extends Element>{} interface Element extends CoroutineContext{}
 <E extends Element>E get(Key<E> key);CoroutineContext plus(CoroutineContext other);
}''')
    emit('kotlinx.coroutines.CoroutineScope','public interface CoroutineScope {kotlin.coroutines.CoroutineContext getCoroutineContext();}')
    emit('kotlinx.coroutines.Job','''public interface Job extends kotlin.coroutines.CoroutineContext.Element{
 public static final Key Key=new Key(); public static final class Key implements kotlin.coroutines.CoroutineContext.Key<Job>{}
 boolean isActive();void cancel(java.util.concurrent.CancellationException cause);
 DisposableHandle invokeOnCompletion(boolean onCancelling,boolean immediately,kotlin.jvm.functions.Function1<Throwable,kotlin.Unit> handler);
}''')
    emit('kotlinx.coroutines.DisposableHandle','public interface DisposableHandle{void dispose();}')
    emit('kotlinx.coroutines.JobImpl','''public class JobImpl implements Job{
 private boolean active=true;private final java.util.List<kotlin.jvm.functions.Function1<Throwable,kotlin.Unit>> handlers=new java.util.ArrayList<>();private DisposableHandle parentHandle;
 public JobImpl(Job parent){if(parent!=null)parentHandle=parent.invokeOnCompletion(true,true,t->{cancel(null);return kotlin.Unit.INSTANCE;});}
 public synchronized boolean isActive(){return active;}
 public boolean childCancelled(Throwable failure){cancel(null);return true;}
 public void cancel(java.util.concurrent.CancellationException c){java.util.List<kotlin.jvm.functions.Function1<Throwable,kotlin.Unit>> pending; synchronized(this){if(!active)return;active=false;pending=new java.util.ArrayList<>(handlers);handlers.clear();}for(kotlin.jvm.functions.Function1<Throwable,kotlin.Unit> h:pending)h.invoke(c);if(parentHandle!=null)parentHandle.dispose();}
 public synchronized DisposableHandle invokeOnCompletion(boolean onCancelling,boolean immediately,kotlin.jvm.functions.Function1<Throwable,kotlin.Unit> handler){if(active)handlers.add(handler);else if(immediately)handler.invoke(null);return ()->{synchronized(this){handlers.remove(handler);}};}
 public <E extends kotlin.coroutines.CoroutineContext.Element>E get(kotlin.coroutines.CoroutineContext.Key<E> key){return key==Job.Key?(E)this:null;}
 public kotlin.coroutines.CoroutineContext plus(kotlin.coroutines.CoroutineContext other){return other;}
}''')
    emit('kotlinx.coroutines.internal.ContextScope','public class ContextScope implements kotlinx.coroutines.CoroutineScope{private final kotlin.coroutines.CoroutineContext context;public ContextScope(kotlin.coroutines.CoroutineContext c){context=c;}public kotlin.coroutines.CoroutineContext getCoroutineContext(){return context;}}')
    emit('kotlinx.coroutines.CoroutineScopeKt','public final class CoroutineScopeKt{public static kotlinx.coroutines.internal.ContextScope CoroutineScope(kotlin.coroutines.CoroutineContext c){return new kotlinx.coroutines.internal.ContextScope(c);}}')
    emit('kotlinx.coroutines.flow.Flow','''public interface Flow<T>{Object current();Runnable observe(java.util.function.Consumer<Object> callback);}''')
    emit('kotlinx.coroutines.flow.StateFlow','public interface StateFlow<T> extends Flow<T>{T getValue();}')
    emit('kotlinx.coroutines.flow.MutableStateFlow','''public class MutableStateFlow<T> implements StateFlow<T>{private T value;private final java.util.List<java.util.function.Consumer<Object>> observers=new java.util.ArrayList<>();public MutableStateFlow(T v){value=v;}public void setValue(T v){value=v;for(java.util.function.Consumer<Object> c:new java.util.ArrayList<>(observers))c.accept(v);}public T getValue(){return value;}public Object current(){return value;}public Runnable observe(java.util.function.Consumer<Object> c){observers.add(c);return ()->observers.remove(c);}public int observerCount(){return observers.size();}}''')
    emit('kotlinx.coroutines.flow.StateFlowImpl','public class StateFlowImpl<T> extends MutableStateFlow<T>{public StateFlowImpl(T v){super(v);}}')
    emit('kotlinx.coroutines.flow.ComputedFlow','''public class ComputedFlow implements Flow<Object>{private final Flow<?>[] inputs;private final java.util.function.Function<Object[],Object> transform;private Object value;private final java.util.List<java.util.function.Consumer<Object>> observers=new java.util.ArrayList<>();private final java.util.List<Runnable> stops=new java.util.ArrayList<>();public ComputedFlow(Flow<?>[] inputs,java.util.function.Function<Object[],Object> transform){this.inputs=inputs;this.transform=transform;}private void update(){value=current();for(java.util.function.Consumer<Object> c:new java.util.ArrayList<>(observers))c.accept(value);}public Object current(){Object[] values=new Object[inputs.length];for(int i=0;i<values.length;i++)values[i]=inputs[i].current();return transform.apply(values);}public Runnable observe(java.util.function.Consumer<Object> c){if(observers.isEmpty())for(Flow<?> f:inputs)stops.add(f.observe(v->update()));observers.add(c);return ()->{observers.remove(c);if(observers.isEmpty()){for(Runnable stop:stops)stop.run();stops.clear();}};}}''')
    for suffix,n in [(2,4),(3,5)]:
        cls='FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$'+str(suffix)
        emit('kotlinx.coroutines.flow.'+cls,'public class '+cls+' extends ComputedFlow {public '+cls+'(Flow<?>[] in,java.util.function.Function<Object[],Object> f){super(in,f);}}')
    emit('kotlinx.coroutines.flow.ReadonlyStateFlow','''public class ReadonlyStateFlow<T> implements StateFlow<T>{private final StateFlow<T> delegate;public ReadonlyStateFlow(StateFlow<T> delegate,kotlinx.coroutines.Job job){this.delegate=delegate;}public T getValue(){return delegate.getValue();}public Object current(){return delegate.current();}public Runnable observe(java.util.function.Consumer<Object> c){return delegate.observe(c);}}''')
    emit('kotlinx.coroutines.flow.SharingStarted','''public interface SharingStarted {public static final Companion Companion=new Companion();public static final class Companion{public static final StartedEagerly Eagerly=new StartedEagerly();public static StartedWhileSubscribed WhileSubscribed$default(Companion c,long stop,int flags){if(stop!=0||flags!=3)throw new AssertionError("changed subscription policy");return new StartedWhileSubscribed();}}}''')
    emit('kotlinx.coroutines.flow.StartedEagerly','public class StartedEagerly implements SharingStarted {}')
    emit('kotlinx.coroutines.flow.StartedWhileSubscribed','public class StartedWhileSubscribed implements SharingStarted {}')
    c2='FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$2';c3='FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$3'
    emit('kotlinx.coroutines.flow.FlowKt',f'''public final class FlowKt {{
 public static {c3} combine(Flow a,Flow b,Flow c,Flow d,Flow e,kotlin.jvm.functions.Function6 fn){{return new {c3}(new Flow[]{{a,b,c,d,e}},v->fn.invoke(v[0],v[1],v[2],v[3],v[4],null));}}
 public static {c2} combine(Flow a,Flow b,Flow c,Flow d,kotlin.jvm.functions.Function5 fn){{return new {c2}(new Flow[]{{a,b,c,d}},v->fn.invoke(v[0],v[1],v[2],v[3],null));}}
 public static ReadonlyStateFlow stateIn(Flow f,kotlinx.coroutines.CoroutineScope scope,SharingStarted policy,Object initial){{if(!(policy instanceof StartedEagerly))throw new AssertionError("Guard collector must stay active across tint detach");MutableStateFlow output=new MutableStateFlow(initial);kotlinx.coroutines.Job job=scope.getCoroutineContext().get(kotlinx.coroutines.Job.Key);if(job==null)throw new AssertionError("Missing owner Job");if(job.isActive()){{output.setValue(f.current());Runnable stop=f.observe(v->output.setValue(v));job.invokeOnCompletion(true,true,t->{{stop.run();return kotlin.Unit.INSTANCE;}});}}return new ReadonlyStateFlow(output,job);}}
}}''')
    model_prefix='capture-v4-verified-classes2/smali/'
    for owner in ['com/android/systemui/power/shared/model/WakefulnessState','com/android/systemui/keyguard/shared/model/KeyguardState','com/android/systemui/keyguard/shared/model/TransitionState']:
        symbols=re.findall(r'^\.field public static final enum (\w+):',donor[model_prefix+owner+'.smali'],re.M)
        emit(owner.replace('/','.'),'public enum '+owner.split('/')[-1]+'{'+','.join(symbols)+';}')
    emit('com.android.systemui.power.shared.model.WakefulnessModel','public final class WakefulnessModel {public final WakefulnessState internalWakefulnessState;public WakefulnessModel(WakefulnessState s){internalWakefulnessState=s;}}')
    emit('com.android.systemui.deviceentry.shared.model.DeviceUnlockStatus','public final class DeviceUnlockStatus{public final boolean isUnlocked;public DeviceUnlockStatus(boolean value){isUnlocked=value;}}')
    emit('com.android.systemui.keyguard.shared.model.TransitionStep','public final class TransitionStep{public final TransitionState transitionState;public final KeyguardState to;public final float value;public TransitionStep(KeyguardState to,TransitionState s,float value){this.to=to;transitionState=s;this.value=value;}}')
    emit('com.android.systemui.util.SecQsUiDisplayModeInteractor','public class SecQsUiDisplayModeInteractor {public enum UiDisplayMode{LARGE(true),NARROW(false),NORMAL(false),SQUARE(false),WALLET(false),WIDE(true),WIDE_WALLET(false);private final boolean popover;UiDisplayMode(boolean p){popover=p;}public boolean getSupportPopOver(){return popover;}}}')
    return sorted(output.rglob('*.java'))

import java.io.File;
public class PamPathProbe {
 public static void main(String[] args) {
  File f=new File(args[0]);
  boolean e=f.exists(),d=f.isDirectory();
  System.out.println("exists="+e+" directory="+d+" gate="+(e&&!d));
 }
}

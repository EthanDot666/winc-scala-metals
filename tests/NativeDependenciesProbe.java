import java.net.ServerSocket;
import java.net.Socket;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.UUID;
import com.sun.jna.Native;
import net.jpountz.lz4.LZ4Factory;
import org.scalasbt.ipcsocket.UnixDomainSocket;
import org.scalasbt.ipcsocket.UnixDomainServerSocket;
import org.scalasbt.ipcsocket.Win32NamedPipeSocket;
import org.scalasbt.ipcsocket.Win32NamedPipeServerSocket;
import com.swoval.files.FileTreeViews;

/** Actual native/fallback dependencies, local-only IPC; no TCP listener. */
public class NativeDependenciesProbe {
  public static void main(String[] args) throws Exception {
    if (Native.POINTER_SIZE != 8) throw new IllegalStateException("Expected 64-bit JNA");
    System.out.println("JNA loaded, os.arch="+System.getProperty("os.arch"));
    byte[] raw="Scala Metals native dependency probe".getBytes(StandardCharsets.UTF_8);
    LZ4Factory lz4=LZ4Factory.fastestInstance();
    if (!Arrays.equals(raw,lz4.fastDecompressor().decompress(lz4.fastCompressor().compress(raw),raw.length))) throw new IllegalStateException("LZ4 failed");
    System.out.println("LZ4 roundtrip: "+lz4);
    // The real public shaded stream entry point initializes its native library;
    // direct calls to internal Zstd native methods do not.
    byte[] compressed=java.util.Base64.getDecoder().decode("KLUv/SAkIQEAU2NhbGEgTWV0YWxzIG5hdGl2ZSBkZXBlbmRlbmN5IHByb2Jl");
    try (var stream=new coursierapi.shaded.zstd.ZstdInputStream(new java.io.ByteArrayInputStream(compressed))) {
      if(!Arrays.equals(raw,stream.readAllBytes()))throw new IllegalStateException("Zstd read failed");
      System.out.println("Optional Coursier shaded Zstd stream decompression passed");
    } catch (LinkageError | java.io.IOException e) {
      // This optional shaded Coursier path already fails on the known-working
      // Linux x64 Metals runtime; the real project/BSP tests below are the gate.
      // Record the result on each architecture, not a false success or a claim
      // that the complete upstream feature set is supported.
      System.out.println("OPTIONAL_COURSIER_ZSTD_UNAVAILABLE: "+e.getClass().getSimpleName()+": "+e.getMessage());
    }
    Path folder=Files.createTempDirectory("metals-filetree-probe-");
    try {
      Files.writeString(folder.resolve("probe.txt"),"synthetic");
      try (var view=FileTreeViews.getDefault(false)) {
        if (view.list(folder,1,p->true).isEmpty()) throw new IllegalStateException("FileTreeView failed");
        System.out.println("FileTreeView: "+view.getClass().getName());
      }
    } finally { Files.deleteIfExists(folder.resolve("probe.txt"));Files.deleteIfExists(folder); }
    boolean win=System.getProperty("os.name").toLowerCase(java.util.Locale.ROOT).contains("win");
    if (win) {
      String folderId=coursier.jniutils.WindowsKnownFolders.knownFolderPath("{F1B32785-6FBA-4FCF-9D55-7B8E7F157091}");
      if (folderId==null||folderId.isBlank()) throw new IllegalStateException("Windows JNI known folder failed");
      System.out.println("Windows JNI known folder resolved (path not printed)");
    }
    Path local=win?null:Files.createTempDirectory("ipcprobe");
    String name=win?"\\\\.\\pipe\\winc-metals-probe-"+UUID.randomUUID():local.resolve("sock").toString();
    try (ServerSocket server=win?new Win32NamedPipeServerSocket(name):new UnixDomainServerSocket(name)) {
      var exchange=java.util.concurrent.CompletableFuture.runAsync(()->{
        try (Socket peer=server.accept()) {
          if (peer.getInputStream().read()!=42)throw new IllegalStateException("wrong payload");
          peer.getOutputStream().write(43);peer.getOutputStream().flush();
        } catch(Exception e){throw new RuntimeException(e);}
      });
      // Server accept creates the named-pipe instance asynchronously. Retry only
      // this fresh local test pipe until it exists; no TCP or global settings.
      Socket opened=null; java.io.IOException last=null;
      long deadline=System.nanoTime()+java.util.concurrent.TimeUnit.SECONDS.toNanos(5);
      do {
        try { opened=win?new Win32NamedPipeSocket(name):new UnixDomainSocket(name); }
        catch(java.io.IOException ex) {last=ex;if(!win)throw ex;Thread.sleep(50);}
      } while(opened==null && System.nanoTime()<deadline);
      if(opened==null)throw last;
      try (Socket client=opened) {
        client.getOutputStream().write(42);client.getOutputStream().flush();
        if(client.getInputStream().read()!=43)throw new IllegalStateException("wrong response");
      }
      exchange.get(10,java.util.concurrent.TimeUnit.SECONDS);
      System.out.println((win?"JNA default Windows named pipe":"Unix domain socket")+" local roundtrip passed");
    } finally { if(local!=null){Files.deleteIfExists(Path.of(name));Files.deleteIfExists(local);} }
  }
}

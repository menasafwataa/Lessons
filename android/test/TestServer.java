import com.almandoub.lessons.LocalServer;
import java.io.File;

public class TestServer {
    public static void main(String[] args) throws Exception {
        File assets = new File(args[0]);
        File cache = new File(args[1]);
        String upstream = args[2];
        int port = Integer.parseInt(args[3]);
        LocalServer s = new LocalServer(cache, new DirAssetSource(assets), upstream);
        int p = s.start(new int[]{port});
        System.out.println("listening on " + p + " cache=" + cache + " upstream=" + upstream);
        Thread.sleep(1000L * 60L * 60L);
    }
}

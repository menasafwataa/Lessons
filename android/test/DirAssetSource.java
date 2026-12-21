import com.almandoub.lessons.LocalServer;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;

/** Desktop stand-in for the APK's assets: reads the same files from a folder. */
public class DirAssetSource implements LocalServer.AssetSource {
    private final File root;
    public DirAssetSource(File root) { this.root = root; }
    public InputStream open(String path) throws IOException {
        File f = new File(root, path);
        if (!f.isFile()) return null;
        return new FileInputStream(f);
    }
}

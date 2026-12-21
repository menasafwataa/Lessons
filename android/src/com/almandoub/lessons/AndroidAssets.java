package com.almandoub.lessons;

import android.content.res.AssetManager;
import java.io.IOException;
import java.io.InputStream;

/** Reads the web app that ships inside the APK. */
public class AndroidAssets implements LocalServer.AssetSource {
    private final AssetManager mgr;

    public AndroidAssets(AssetManager mgr) { this.mgr = mgr; }

    public InputStream open(String path) throws IOException {
        try {
            return mgr.open(path);
        } catch (IOException e) {
            return null;
        }
    }
}

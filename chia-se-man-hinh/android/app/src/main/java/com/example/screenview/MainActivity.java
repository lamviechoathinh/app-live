package com.example.screenview;

import android.app.Activity;
import android.content.pm.ActivityInfo;
import android.graphics.*;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import java.io.InputStream;
import java.net.*;

public class MainActivity extends Activity {
    private volatile int session;
    private volatile boolean paused;
    private boolean viewing;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        showHome();
    }

    private Button button(ViewGroup parent, String text, View.OnClickListener l) {
        Button btn = new Button(this);
        btn.setText(text);
        btn.setAllCaps(false);
        btn.setOnClickListener(l);
        parent.addView(btn);
        return btn;
    }

    private EditText field(ViewGroup parent, String hint, String value, int type) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setText(value);
        e.setInputType(type);
        e.setTextColor(Color.WHITE);
        e.setHintTextColor(Color.GRAY);
        parent.addView(e);
        return e;
    }

    private void showHome() {
        session++;
        viewing = false;
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(64, 96, 64, 64);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.logo);
        box.addView(logo, 220, 220);
        TextView title = new TextView(this);
        title.setText("ScreenLink");
        title.setTextSize(28);
        title.setTextColor(Color.WHITE);
        title.setGravity(Gravity.CENTER);
        box.addView(title);
        EditText ip = field(box, "IP máy tính", getPreferences(0).getString("ip", ""), 3);
        EditText pin = field(box, "Mã PIN", "", 2);
        button(box, "Kết nối", v -> {
            String host = ip.getText().toString().trim();
            getPreferences(0).edit().putString("ip", host).apply();
            showViewer("http://" + host + ":8765/frame?pin=" + pin.getText().toString().trim());
        });
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xFF111827);
        scroll.addView(box);
        setContentView(scroll);
    }

    private void showViewer(String url) {
        viewing = true;
        paused = false;
        int mine = ++session;
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        ImageView screen = new ImageView(this);
        root.addView(screen, -1, -1);
        TextView status = new TextView(this);
        status.setTextColor(Color.YELLOW);
        status.setText("Đang kết nối...");
        root.addView(status);
        LinearLayout menu = new LinearLayout(this);
        button(menu, "Dừng", v -> {
            paused = !paused;
            ((Button) v).setText(paused ? "Xem tiếp" : "Dừng");
        });
        button(menu, "Xoay", v -> setRequestedOrientation(
            getResources().getConfiguration().orientation == 1
                ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                : ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT));
        button(menu, "Phóng to", v -> screen.setScaleType(
            screen.getScaleType() == ImageView.ScaleType.CENTER_CROP
                ? ImageView.ScaleType.FIT_CENTER : ImageView.ScaleType.CENTER_CROP));
        button(menu, "Thoát", v -> showHome());
        root.addView(menu, new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL));
        screen.setOnClickListener(v -> menu.setVisibility(menu.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE));
        setContentView(root);

        new Thread(() -> {
            while (mine == session) {
                Bitmap bmp = null;
                String problem = "Mất kết nối, đang thử lại...";
                try {
                    if (paused) { Thread.sleep(200); continue; }
                    HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                    c.setConnectTimeout(3000);
                    c.setReadTimeout(3000);
                    if (c.getResponseCode() == 403) problem = "Sai mã PIN. Bấm Thoát và nhập lại.";
                    else try (InputStream in = c.getInputStream()) { bmp = BitmapFactory.decodeStream(in); }
                } catch (Exception e) { }
                Bitmap frame = bmp;
                String text = frame == null ? problem : "";
                runOnUiThread(() -> {
                    if (frame != null) screen.setImageBitmap(frame);
                    status.setText(text);
                });
                if (text.startsWith("Sai")) break;
                try { Thread.sleep(frame == null ? 1000 : 30); } catch (InterruptedException e) { break; }
            }
        }).start();
    }

    @Override protected void onDestroy() { session++; super.onDestroy(); }

    @Override public void onBackPressed() {
        if (viewing) showHome(); else super.onBackPressed();
    }
}

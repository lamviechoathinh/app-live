package com.example.screenview;

import android.app.Activity;
import android.os.Bundle;
import android.text.InputType;
import android.view.WindowManager;
import android.webkit.WebView;
import android.widget.*;

public class MainActivity extends Activity {
    private WebView web;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        showForm();
    }

    private void showForm() {
        web = null;
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(48, 96, 48, 48);
        EditText ip = new EditText(this);
        ip.setHint("IP máy tính, vd 192.168.1.10");
        ip.setInputType(InputType.TYPE_CLASS_PHONE);
        ip.setText(getPreferences(0).getString("ip", ""));
        EditText pin = new EditText(this);
        pin.setHint("Mã PIN");
        pin.setInputType(InputType.TYPE_CLASS_NUMBER);
        Button go = new Button(this);
        go.setText("Kết nối");
        go.setOnClickListener(v -> {
            String host = ip.getText().toString().trim();
            getPreferences(0).edit().putString("ip", host).apply();
            web = new WebView(this);
            web.getSettings().setBuiltInZoomControls(true);
            web.getSettings().setDisplayZoomControls(false);
            setContentView(web);
            web.loadUrl("http://" + host + ":8765/?pin=" + pin.getText().toString().trim());
        });
        box.addView(ip);
        box.addView(pin);
        box.addView(go);
        setContentView(box);
    }

    @Override public void onBackPressed() {
        if (web != null) { web.destroy(); showForm(); }
        else super.onBackPressed();
    }
}

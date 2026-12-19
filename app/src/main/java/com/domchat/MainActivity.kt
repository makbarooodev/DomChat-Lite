package com.domchat

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.view.Gravity
import android.widget.*
import okhttp3.*
import okio.ByteString

class MainActivity : Activity() {
    private val client = OkHttpClient()
    private var socket: WebSocket? = null
    private lateinit var log: LinearLayout
    private lateinit var address: EditText
    private lateinit var input: EditText
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(18,18,18,18); setBackgroundColor(Color.WHITE) }
        status = TextView(this).apply { text = "Belum terhubung"; setTextColor(Color.DKGRAY) }
        address = EditText(this).apply { hint = "ws://IP-DEBIAN:8765"; setSingleLine(true); setText("ws://192.168.1.10:8765") }
        val connect = Button(this).apply { text = "Hubungkan"; setOnClickListener { connect() } }
        log = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(this).apply { addView(log) }
        input = EditText(this).apply { hint = "Tulis pesan..." }
        val send = Button(this).apply { text = "Kirim"; setOnClickListener { sendMessage() } }
        root.addView(status); root.addView(address); root.addView(connect)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(input); root.addView(send)
        setContentView(root)
    }

    private fun connect() {
        socket?.close(1000, "reconnect")
        val request = Request.Builder().url(address.text.toString().trim()).build()
        socket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) { runOnUiThread { status.text = "Terhubung" } }
            override fun onMessage(webSocket: WebSocket, text: String) { runOnUiThread { addLine("Debian: $text", Gravity.START) } }
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) { runOnUiThread { status.text = "Gagal: ${t.message}" } }
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) { runOnUiThread { status.text = "Terputus" } }
        })
    }

    private fun sendMessage() {
        val message = input.text.toString().trim()
        if (message.isNotEmpty() && socket?.send(message) == true) {
            addLine("Saya: $message", Gravity.END); input.text.clear()
        }
    }

    private fun addLine(message: String, gravity: Int) {
        val line = TextView(this).apply { text = message; textSize = 16f; setTextColor(Color.BLACK); setPadding(8,10,8,10); this.gravity = gravity }
        log.addView(line)
    }

    override fun onDestroy() { socket?.close(1000, "app closed"); client.dispatcher.executorService.shutdown(); super.onDestroy() }
}

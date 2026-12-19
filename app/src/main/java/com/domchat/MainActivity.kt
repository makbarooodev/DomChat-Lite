package com.domchat
import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.view.Gravity
import android.widget.*
import okhttp3.*
import java.util.concurrent.TimeUnit
class MainActivity : Activity() {
 private val client=OkHttpClient.Builder().readTimeout(0,TimeUnit.MILLISECONDS).build()
 private var socket:WebSocket?=null
 private lateinit var log:LinearLayout
 private lateinit var address:EditText
 private lateinit var message:EditText
 override fun onCreate(savedInstanceState:Bundle?) { super.onCreate(savedInstanceState)
  val root=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(18,18,18,18) }
  address=EditText(this).apply { hint="ws://192.168.1.x:8765"; setSingleLine() }
  val connect=Button(this).apply { text="Connect" }
  log=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL }
  val scroll=ScrollView(this).apply { addView(log) }
  message=EditText(this).apply { hint="Tulis pesan..." }
  val send=Button(this).apply { text="Kirim" }
  root.addView(address); root.addView(connect); root.addView(scroll,LinearLayout.LayoutParams(-1,0,1f)); root.addView(message); root.addView(send); setContentView(root)
  connect.setOnClickListener { socket?.close(1000,"reconnect"); socket=client.newWebSocket(Request.Builder().url(address.text.toString().trim()).build(),object:WebSocketListener(){ override fun onOpen(ws:WebSocket,response:Response){runOnUiThread{addLine("Terhubung",false)}}; override fun onMessage(ws:WebSocket,text:String){runOnUiThread{addLine(text,false)}}; override fun onFailure(ws:WebSocket,t:Throwable,response:Response?){runOnUiThread{addLine("Koneksi gagal: "+t.message,false)}} }) }
  send.setOnClickListener { val value=message.text.toString().trim(); if(value.isNotEmpty() && socket?.send(value)==true){addLine(value,true);message.text.clear()} }
 }
 private fun addLine(value:String,mine:Boolean){ log.addView(TextView(this).apply{text=value;textSize=16f;setTextColor(Color.DKGRAY);setPadding(4,10,4,10);gravity=if(mine) Gravity.END else Gravity.START}) }
 override fun onDestroy(){socket?.close(1000,"closed");client.dispatcher.executorService.shutdown();super.onDestroy()}
}

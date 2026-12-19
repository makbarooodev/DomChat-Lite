package com.domchat.lite
import android.content.ContentValues
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.MediaStore
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.*
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.io.File
import java.util.UUID

class MainActivity:ComponentActivity() {
 private lateinit var database:ChatDatabase
 override fun onCreate(savedInstanceState:Bundle?) {
  super.onCreate(savedInstanceState); database=ChatDatabase(this)
  WindowCompat.setDecorFitsSystemWindows(window,false)
  WindowInsetsControllerCompat(window,window.decorView).apply {
   hide(WindowInsetsCompat.Type.systemBars())
   systemBarsBehavior=WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
  }
  setContent {
   val scope=rememberCoroutineScope()
   var server by remember { mutableStateOf<ServerAddress?>(null) }
   var status by remember { mutableStateOf("Belum terhubung ke perangkat LAN") }
   var messages by remember { mutableStateOf(database.all()) }
   val picker=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri:Uri? ->
    if(uri!=null)scope.launch {
     val target=server
     if(target==null){status="Hubungkan ke perangkat Debian terlebih dahulu";return@launch}
     try {
      val name=contentResolver.query(uri,null,null,null,null)?.use { c ->
       val idx=c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
       if(idx>=0 && c.moveToFirst())c.getString(idx) else null
      } ?: "file-${UUID.randomUUID()}"
      val mime=contentResolver.getType(uri) ?: "application/octet-stream"
      val bytes=contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: error("File tidak bisa dibaca")
      val sent=ChatConnection(target).upload("Android",name,mime,bytes)
      database.save(sent); messages=database.all(); status="File terkirim"
     } catch(e:Exception){status="Gagal mengirim file: ${e.message}"}
    }
   }
   LaunchedEffect(server) {
    val target=server ?: return@LaunchedEffect
    while(true) {
     try { ChatConnection(target).fetchMessages().forEach(database::save); messages=database.all(); status="Terhubung • ${target.host}" }
     catch(e:Exception){status="Koneksi bermasalah: ${e.message ?: "mencoba lagi"}"}
     delay(2200)
    }
   }
   MaterialTheme(colorScheme=darkColorScheme(primary=androidx.compose.ui.graphics.Color(0xFF9B7BFF),secondary=androidx.compose.ui.graphics.Color(0xFFB9A6FF))) {
    ChatScreen(messages,status,
     onDiscover={scope.launch {
      status="Mencari perangkat di jaringan lokal…"
      server=Discovery.findServer()
      status=if(server!=null)"Terhubung • ${server!!.host}" else "Perangkat Debian tidak ditemukan"
     }},
     onSend={body->scope.launch {
      val target=server
      if(target==null){status="Hubungkan ke perangkat Debian dahulu";return@launch}
      try {database.save(ChatConnection(target).sendMessage("Android",body));messages=database.all();status="Pesan terkirim"}
      catch(e:Exception){status="Gagal mengirim: ${e.message}"}
     }},
     onPickFile={picker.launch(arrayOf("*/*"))},
     onDownload={att->scope.launch {
      val target=server
      if(target==null){status="Belum terhubung";return@launch}
      try {
       val (name,bytes)=ChatConnection(target).download(att.id)
       if(Build.VERSION.SDK_INT>=29) {
        val values=ContentValues().apply {
         put(MediaStore.Downloads.DISPLAY_NAME,name)
         put(MediaStore.Downloads.MIME_TYPE,att.mime)
         put(MediaStore.Downloads.RELATIVE_PATH,"Download/DomChat Lite")
        }
        val uri=contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,values) ?: error("Tidak bisa menyimpan file")
        contentResolver.openOutputStream(uri)?.use { it.write(bytes) } ?: error("Gagal menulis file")
       } else {
        val dir=File(getExternalFilesDir(null),"DomChat Lite").apply {mkdirs()}
        File(dir,name).writeBytes(bytes)
       }
       status="File tersimpan di Download/DomChat Lite"
      } catch(e:Exception){status="Gagal menyimpan: ${e.message}"}
     }}
    )
   }
  }
 }
}
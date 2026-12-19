package com.domchat.lite

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.*
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private lateinit var database: ChatDatabase

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        database = ChatDatabase(this)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }

        setContent {
            val scope = rememberCoroutineScope()
            var server by remember { mutableStateOf<ServerAddress?>(null) }
            var status by remember { mutableStateOf("Belum terhubung ke server") }
            var messages by remember { mutableStateOf(database.all()) }

            LaunchedEffect(server) {
                val target = server ?: return@LaunchedEffect
                while (true) {
                    try {
                        ChatConnection(target).fetchMessages().forEach(database::save)
                        messages = database.all()
                        status = "Terhubung: ${target.host}"
                    } catch (e: Exception) {
                        status = "Koneksi terputus: ${e.message ?: "mencoba lagi"}"
                    }
                    delay(2000)
                }
            }

            MaterialTheme(colorScheme = darkColorScheme()) {
                ChatScreen(
                    messages = messages,
                    status = status,
                    onDiscover = {
                        scope.launch {
                            status = "Mencari server di jaringan lokal…"
                            server = Discovery.findServer()
                            status = if (server != null) "Server ditemukan: ${server!!.host}" else "Server tidak ditemukan. Pastikan satu Wi-Fi."
                        }
                    },
                    onSend = { body ->
                        scope.launch {
                            val target = server
                            if (target == null) { status = "Cari server terlebih dahulu"; return@launch }
                            try {
                                val message = ChatConnection(target).sendMessage("Android", body)
                                database.save(message)
                                messages = database.all()
                                status = "Pesan terkirim"
                            } catch (e: Exception) {
                                status = "Gagal mengirim: ${e.message ?: "koneksi terputus"}"
                            }
                        }
                    }
                )
            }
        }
    }
}

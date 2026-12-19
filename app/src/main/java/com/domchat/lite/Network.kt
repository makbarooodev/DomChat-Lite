package com.domchat.lite

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.util.UUID

data class ChatMessage(val id: String, val sender: String, val text: String, val timestamp: Long)

class ChatConnection(private val address: ServerAddress) {
    suspend fun sendMessage(sender: String, text: String): ChatMessage = withContext(Dispatchers.IO) {
        require(text.isNotBlank()) { "Pesan tidak boleh kosong" }
        Socket().use { socket ->
            socket.connect(InetSocketAddress(address.host, address.port), 4000)
            socket.soTimeout = 5000
            val output = DataOutputStream(socket.getOutputStream())
            val input = DataInputStream(socket.getInputStream())
            val payload = JSONObject()
                .put("type", "message")
                .put("id", UUID.randomUUID().toString())
                .put("sender", sender)
                .put("text", text)
                .put("timestamp", System.currentTimeMillis())
                .toString().toByteArray(Charsets.UTF_8)
            require(payload.size <= Config.MAX_FRAME_SIZE) { "Pesan terlalu besar" }
            output.writeInt(payload.size)
            output.write(payload)
            output.flush()
            val size = input.readInt()
            require(size in 1..Config.MAX_FRAME_SIZE) { "Respons server tidak valid" }
            val response = ByteArray(size)
            input.readFully(response)
            val json = JSONObject(String(response, Charsets.UTF_8))
            ChatMessage(json.getString("id"), json.getString("sender"), json.getString("text"), json.getLong("timestamp"))
        }
    }
}

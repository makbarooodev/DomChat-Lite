package com.domchat.lite

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import org.json.JSONArray
import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.util.UUID

data class ChatMessage(val id: String, val sender: String, val text: String, val timestamp: Long)

class ChatConnection(private val address: ServerAddress) {
    private suspend fun request(payload: JSONObject): JSONObject = withContext(Dispatchers.IO) {
        Socket().use { socket ->
            socket.connect(InetSocketAddress(address.host, address.port), 4000)
            socket.soTimeout = 5000
            val output = DataOutputStream(socket.getOutputStream())
            val input = DataInputStream(socket.getInputStream())
            val raw = payload.toString().toByteArray(Charsets.UTF_8)
            require(raw.size <= Config.MAX_FRAME_SIZE) { "Permintaan terlalu besar" }
            output.writeInt(raw.size)
            output.write(raw)
            output.flush()
            val size = input.readInt()
            require(size in 1..Config.MAX_FRAME_SIZE) { "Respons server tidak valid" }
            val response = ByteArray(size)
            input.readFully(response)
            JSONObject(String(response, Charsets.UTF_8))
        }
    }

    suspend fun sendMessage(sender: String, text: String): ChatMessage {
        require(text.isNotBlank()) { "Pesan tidak boleh kosong" }
        val json = request(JSONObject()
            .put("type", "message")
            .put("id", UUID.randomUUID().toString())
            .put("sender", sender)
            .put("text", text)
            .put("timestamp", System.currentTimeMillis()))
        return ChatMessage(json.getString("id"), json.getString("sender"),
            json.getString("text"), json.getLong("timestamp"))
    }

    suspend fun fetchMessages(): List<ChatMessage> {
        val json = request(JSONObject().put("type", "history"))
        val array: JSONArray = json.getJSONArray("messages")
        return buildList {
            for (index in 0 until array.length()) {
                val item = array.getJSONObject(index)
                add(ChatMessage(item.getString("id"), item.getString("sender"),
                    item.getString("text"), item.getLong("timestamp")))
            }
        }
    }
}

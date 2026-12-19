package com.domchat.lite

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.InetSocketAddress

data class ServerAddress(val host: String, val port: Int = Config.CHAT_PORT)

object Discovery {
    suspend fun findServer(): ServerAddress? = withContext(Dispatchers.IO) {
        try {
            DatagramSocket().use { socket ->
                socket.broadcast = true
                socket.soTimeout = 1800
                val bytes = Config.DISCOVERY_REQUEST.toByteArray()
                socket.send(DatagramPacket(bytes, bytes.size, InetAddress.getByName("255.255.255.255"), Config.DISCOVERY_PORT))
                val buffer = ByteArray(512)
                val packet = DatagramPacket(buffer, buffer.size)
                socket.receive(packet)
                val response = String(packet.data, 0, packet.length).trim()
                if (response.startsWith("DOMCHAT_SERVER_V1")) ServerAddress(packet.address.hostAddress ?: return@withContext null)
                else null
            }
        } catch (_: Exception) { null }
    }
}

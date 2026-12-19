package com.domchat.lite
import android.util.Base64
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.util.UUID

data class Attachment(val id:String,val filename:String,val mime:String,val size:Long)
data class ChatMessage(val id:String,val sender:String,val text:String,val timestamp:Long,val attachment:Attachment?=null)

class ChatConnection(private val address:ServerAddress) {
 private suspend fun request(payload:JSONObject):JSONObject=withContext(Dispatchers.IO) {
  Socket().use { socket ->
   socket.connect(InetSocketAddress(address.host,address.port),5000); socket.soTimeout=20000
   val out=DataOutputStream(socket.getOutputStream()); val input=DataInputStream(socket.getInputStream())
   val raw=payload.toString().toByteArray(Charsets.UTF_8)
   require(raw.size<=Config.MAX_FRAME_SIZE){"Permintaan terlalu besar"}
   out.writeInt(raw.size); out.write(raw); out.flush()
   val size=input.readInt(); require(size in 1..Config.MAX_FRAME_SIZE){"Respons server tidak valid"}
   val bytes=ByteArray(size); input.readFully(bytes); JSONObject(String(bytes,Charsets.UTF_8))
  }
 }
 private fun attachment(obj:JSONObject):Attachment? {
  if(obj.isNull("attachment"))return null
  val a=obj.getJSONObject("attachment")
  return Attachment(a.getString("id"),a.getString("filename"),a.optString("mime","application/octet-stream"),a.optLong("size"))
 }
 private fun parse(obj:JSONObject)=ChatMessage(obj.getString("id"),obj.getString("sender"),obj.optString("text",""),obj.getLong("timestamp"),attachment(obj))
 suspend fun sendMessage(sender:String,text:String):ChatMessage {
  require(text.isNotBlank()){"Pesan tidak boleh kosong"}
  return parse(request(JSONObject().put("type","message").put("id",UUID.randomUUID().toString()).put("sender",sender).put("text",text).put("timestamp",System.currentTimeMillis())))
 }
 suspend fun fetchMessages():List<ChatMessage> {
  val array:JSONArray=request(JSONObject().put("type","history")).getJSONArray("messages")
  return buildList { for(i in 0 until array.length())add(parse(array.getJSONObject(i))) }
 }
 suspend fun upload(sender:String,filename:String,mime:String,bytes:ByteArray):ChatMessage {
  require(bytes.isNotEmpty() && bytes.size<=12*1024*1024){"Ukuran file maksimal 12 MB"}
  return parse(request(JSONObject().put("type","upload").put("sender",sender).put("filename",filename).put("mime",mime).put("data",Base64.encodeToString(bytes,Base64.NO_WRAP))))
 }
 suspend fun download(id:String):Pair<String,ByteArray> {
  val obj=request(JSONObject().put("type","download").put("id",id))
  return obj.getString("filename") to Base64.decode(obj.getString("data"),Base64.DEFAULT)
 }
}
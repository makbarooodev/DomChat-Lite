package com.domchat.lite
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun ChatScreen(messages:List<ChatMessage>,status:String,onDiscover:()->Unit,onSend:(String)->Unit,onPickFile:()->Unit,onDownload:(Attachment)->Unit) {
 var draft by remember { mutableStateOf("") }
 val purple=Color(0xFF8B5CF6)
 Scaffold(containerColor=Color(0xFF10111A)) { padding ->
  Column(Modifier.fillMaxSize().padding(padding)) {
   Row(Modifier.fillMaxWidth().background(Color(0xFF191B29)).padding(horizontal=18.dp,vertical=13.dp),verticalAlignment=Alignment.CenterVertically) {
    Text("☎",color=purple,style=MaterialTheme.typography.headlineLarge,fontWeight=FontWeight.Bold)
    Spacer(Modifier.width(10.dp))
    Column(Modifier.weight(1f)) {
     Text("DomChat Lite",color=Color.White,style=MaterialTheme.typography.titleLarge,fontWeight=FontWeight.Bold)
     Text(status,color=Color(0xFFAAA7C0),style=MaterialTheme.typography.labelSmall)
    }
    TextButton(onClick=onDiscover){Text("Cari LAN",color=Color(0xFFC4B5FD))}
   }
   LazyColumn(Modifier.weight(1f).fillMaxWidth().padding(horizontal=12.dp),contentPadding=PaddingValues(vertical=12.dp)) {
    items(messages,key={it.id}) { msg ->
     val own=msg.sender=="Android"
     Row(Modifier.fillMaxWidth(),horizontalArrangement=if(own)Arrangement.End else Arrangement.Start) {
      Column(Modifier.widthIn(max=310.dp).padding(vertical=4.dp)
       .background(if(own)Color(0xFF5636A6) else Color(0xFF242638),RoundedCornerShape(topStart=18.dp,topEnd=18.dp,bottomStart=if(own)18.dp else 5.dp,bottomEnd=if(own)5.dp else 18.dp))
       .padding(horizontal=13.dp,vertical=9.dp)) {
       Text(msg.sender,color=Color(0xFFD5C8FF),style=MaterialTheme.typography.labelSmall,fontWeight=FontWeight.Bold)
       if(msg.text.isNotBlank())Text(msg.text,color=Color.White,style=MaterialTheme.typography.bodyLarge)
       msg.attachment?.let { att ->
        TextButton(onClick={onDownload(att)},contentPadding=PaddingValues(vertical=2.dp)) {
         Text("📎 ${att.filename} • ${(att.size/1024).coerceAtLeast(1)} KB",color=Color(0xFFE2D8FF))
        }
       }
       Text(SimpleDateFormat("HH:mm",Locale.getDefault()).format(Date(msg.timestamp)),color=Color(0xFFB8B2D0),style=MaterialTheme.typography.labelSmall,modifier=Modifier.align(Alignment.End))
      }
     }
    }
   }
   Row(Modifier.fillMaxWidth().background(Color(0xFF191B29)).padding(9.dp),verticalAlignment=Alignment.CenterVertically) {
    IconButton(onClick=onPickFile){Text("📎",color=Color(0xFFC4B5FD))}
    IconButton(onClick={draft+="😊"}){Text("😊")}
    OutlinedTextField(value=draft,onValueChange={draft=it},modifier=Modifier.weight(1f),placeholder={Text("Tulis pesan…")},shape=RoundedCornerShape(22.dp),maxLines=4)
    Spacer(Modifier.width(6.dp))
    Button(onClick={if(draft.isNotBlank()){onSend(draft);draft=""}},shape=RoundedCornerShape(18.dp),contentPadding=PaddingValues(horizontal=14.dp,vertical=12.dp)){Text("➤")}
   }
  }
 }
}
package com.domchat.lite

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

@Composable
fun ChatScreen(
    messages: List<ChatMessage>,
    status: String,
    onDiscover: () -> Unit,
    onSend: (String) -> Unit
) {
    var draft by remember { mutableStateOf("") }
    Scaffold { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(16.dp)) {
            Text("DomChat Lite", style = MaterialTheme.typography.headlineMedium)
            Text(status, style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(12.dp))
            OutlinedButton(onClick = onDiscover) { Text("Cari server LAN") }
            LazyColumn(Modifier.weight(1f).fillMaxWidth(), reverseLayout = false) {
                items(messages, key = { it.id }) { msg ->
                    Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                        Column(Modifier.padding(12.dp)) {
                            Text(msg.sender, style = MaterialTheme.typography.labelMedium)
                            Text(msg.text)
                        }
                    }
                }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(draft, { draft = it }, Modifier.weight(1f), placeholder = { Text("Tulis pesan…") }, singleLine = true)
                Button(onClick = { if (draft.isNotBlank()) { onSend(draft); draft = "" } }) { Text("Kirim") }
            }
        }
    }
}

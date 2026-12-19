package com.domchat.lite

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

class ChatDatabase(context: Context) : SQLiteOpenHelper(context, "domchat.db", null, 1) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE messages (id TEXT PRIMARY KEY, sender TEXT NOT NULL, body TEXT NOT NULL, timestamp INTEGER NOT NULL)")
    }
    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) = Unit
    fun save(message: ChatMessage) {
        writableDatabase.execSQL(
            "INSERT OR IGNORE INTO messages(id, sender, body, timestamp) VALUES(?, ?, ?, ?)",
            arrayOf(message.id, message.sender, message.text, message.timestamp)
        )
    }
    fun all(): List<ChatMessage> {
        val result = mutableListOf<ChatMessage>()
        readableDatabase.rawQuery("SELECT id, sender, body, timestamp FROM messages ORDER BY timestamp", null).use { c ->
            while (c.moveToNext()) result += ChatMessage(c.getString(0), c.getString(1), c.getString(2), c.getLong(3))
        }
        return result
    }
}

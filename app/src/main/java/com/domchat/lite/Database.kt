package com.domchat.lite
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

class ChatDatabase(context:Context):SQLiteOpenHelper(context,"domchat.db",null,2) {
 override fun onCreate(db:SQLiteDatabase) {
  db.execSQL("CREATE TABLE messages (id TEXT PRIMARY KEY,sender TEXT NOT NULL,body TEXT NOT NULL,timestamp INTEGER NOT NULL,attachment_id TEXT,filename TEXT,mime TEXT,size INTEGER)")
 }
 override fun onUpgrade(db:SQLiteDatabase,oldVersion:Int,newVersion:Int) {
  if(oldVersion<2) {
   db.execSQL("ALTER TABLE messages ADD COLUMN attachment_id TEXT")
   db.execSQL("ALTER TABLE messages ADD COLUMN filename TEXT")
   db.execSQL("ALTER TABLE messages ADD COLUMN mime TEXT")
   db.execSQL("ALTER TABLE messages ADD COLUMN size INTEGER")
  }
 }
 fun save(m:ChatMessage) {
  writableDatabase.execSQL("INSERT OR IGNORE INTO messages(id,sender,body,timestamp,attachment_id,filename,mime,size) VALUES(?,?,?,?,?,?,?,?)",
   arrayOf(m.id,m.sender,m.text,m.timestamp,m.attachment?.id,m.attachment?.filename,m.attachment?.mime,m.attachment?.size))
 }
 fun all():List<ChatMessage> {
  val out=mutableListOf<ChatMessage>()
  readableDatabase.rawQuery("SELECT id,sender,body,timestamp,attachment_id,filename,mime,size FROM messages ORDER BY timestamp",null).use { c ->
   while(c.moveToNext()) {
    val att=if(c.isNull(4))null else Attachment(c.getString(4),c.getString(5),c.getString(6)?: "application/octet-stream",if(c.isNull(7))0 else c.getLong(7))
    out+=ChatMessage(c.getString(0),c.getString(1),c.getString(2),c.getLong(3),att)
   }
  }
  return out
 }
}
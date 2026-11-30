package space.skipit.biblion.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.Upsert
import kotlinx.coroutines.flow.Flow

/** Progresul pe lectii. */
@Entity(tableName = "lesson_progress")
data class LessonProgress(
    @PrimaryKey val lessonId: String,
    val completed: Boolean,
    val bestCorrect: Int,
    val total: Int,
    val completedAt: Long,
    /** Cate runde din lectie s-au facut (lectia e terminata cand ajunge la numarul de runde). */
    val roundsDone: Int = 0,
)

/** Un cuvant in repetitia spatiata (sistem Leitner cu 5 cutii). */
@Entity(tableName = "srs_card")
data class SrsCard(
    @PrimaryKey val key: String,
    val box: Int,
    val dueDay: Long,
    val reviews: Int,
    val correct: Int,
)

@Dao
interface ProgressDao {
    @Query("SELECT * FROM lesson_progress")
    fun all(): Flow<List<LessonProgress>>

    @Query("SELECT * FROM lesson_progress WHERE lessonId = :id")
    suspend fun get(id: String): LessonProgress?

    @Upsert
    suspend fun upsert(p: LessonProgress)

    @Upsert
    suspend fun upsertAll(p: List<LessonProgress>)

    @Query("DELETE FROM lesson_progress")
    suspend fun clear()
}

@Dao
interface SrsDao {
    @Query("SELECT * FROM srs_card")
    fun all(): Flow<List<SrsCard>>

    @Query("SELECT * FROM srs_card WHERE dueDay <= :today ORDER BY box, dueDay")
    suspend fun due(today: Long): List<SrsCard>

    @Query("SELECT * FROM srs_card")
    suspend fun allNow(): List<SrsCard>

    @Query("SELECT * FROM srs_card WHERE `key` = :key")
    suspend fun get(key: String): SrsCard?

    @Upsert
    suspend fun upsert(c: SrsCard)

    @Query("DELETE FROM srs_card")
    suspend fun clear()
}

@Database(entities = [LessonProgress::class, SrsCard::class], version = 2, exportSchema = false)
abstract class UserDb : RoomDatabase() {
    abstract fun progress(): ProgressDao
    abstract fun srs(): SrsDao

    companion object {
        fun create(context: Context): UserDb =
            Room.databaseBuilder(context, UserDb::class.java, "user.db").addMigrations(MIGRATION_1_2).build()

        /** v2: runde pe lectie. Lectiile deja terminate raman terminate. */
        private val MIGRATION_1_2 = object : androidx.room.migration.Migration(1, 2) {
            override fun migrate(db: androidx.sqlite.db.SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE lesson_progress ADD COLUMN roundsDone INTEGER NOT NULL DEFAULT 0")
                db.execSQL("UPDATE lesson_progress SET roundsDone = 99 WHERE completed = 1")
            }
        }
    }
}

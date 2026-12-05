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

/** Un exercitiu gresit (pentru minijocul „Greselile mele”). */
@Entity(tableName = "mistake", primaryKeys = ["lessonId", "exIndex"])
data class Mistake(val lessonId: String, val exIndex: Int, val at: Long)

@Dao
interface MistakeDao {
    @Query("SELECT * FROM mistake ORDER BY at DESC")
    fun all(): Flow<List<Mistake>>

    @Query("SELECT * FROM mistake WHERE lessonId IN (:lessonIds) ORDER BY at DESC LIMIT :limit")
    suspend fun recentIn(lessonIds: List<String>, limit: Int): List<Mistake>

    @Query("DELETE FROM mistake WHERE lessonId IN (:lessonIds)")
    suspend fun deleteIn(lessonIds: List<String>)

    @Upsert
    suspend fun upsert(m: Mistake)

    @Query("DELETE FROM mistake WHERE lessonId = :lessonId AND exIndex = :exIndex")
    suspend fun delete(lessonId: String, exIndex: Int)

    @Query("SELECT * FROM mistake")
    suspend fun allNow(): List<Mistake>

    @Query("DELETE FROM mistake")
    suspend fun clear()
}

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

    @Query("DELETE FROM lesson_progress WHERE lessonId IN (:lessonIds)")
    suspend fun deleteIn(lessonIds: List<String>)

    @Query("SELECT * FROM lesson_progress")
    suspend fun allNow(): List<LessonProgress>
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

    /** Cartonasele unei limbi: cheile incep cu prefixul ei (G… / H…). */
    @Query("DELETE FROM srs_card WHERE `key` LIKE :prefix || '%'")
    suspend fun deletePrefix(prefix: String)
}

@Database(entities = [LessonProgress::class, SrsCard::class, Mistake::class], version = 3, exportSchema = false)
abstract class UserDb : RoomDatabase() {
    abstract fun progress(): ProgressDao
    abstract fun srs(): SrsDao
    abstract fun mistakes(): MistakeDao

    companion object {
        fun create(context: Context): UserDb =
            Room.databaseBuilder(context, UserDb::class.java, "user.db").addMigrations(MIGRATION_1_2, MIGRATION_2_3).build()

        /** v3: exercitiile gresite. */
        private val MIGRATION_2_3 = object : androidx.room.migration.Migration(2, 3) {
            override fun migrate(db: androidx.sqlite.db.SupportSQLiteDatabase) {
                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS mistake (lessonId TEXT NOT NULL, exIndex INTEGER NOT NULL, " +
                        "at INTEGER NOT NULL, PRIMARY KEY(lessonId, exIndex))",
                )
            }
        }

        /** v2: runde pe lectie. Lectiile deja terminate raman terminate. */
        private val MIGRATION_1_2 = object : androidx.room.migration.Migration(1, 2) {
            override fun migrate(db: androidx.sqlite.db.SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE lesson_progress ADD COLUMN roundsDone INTEGER NOT NULL DEFAULT 0")
                db.execSQL("UPDATE lesson_progress SET roundsDone = 99 WHERE completed = 1")
            }
        }
    }
}

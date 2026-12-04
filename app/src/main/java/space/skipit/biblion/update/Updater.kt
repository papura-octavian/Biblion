package space.skipit.biblion.update

import android.content.Context
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/** O versiune publicata pe GitHub, mai noua decat cea instalata. */
data class Release(val version: String, val notes: String, val apkUrl: String)

/**
 * Singurul loc din aplicatie care foloseste internetul: intreaba GitHub care e ultimul release
 * si, daca utilizatorul vrea, descarca APK-ul si deschide ecranul Android de instalare.
 * Nu se trimite nimic despre utilizator; cererea e la fel pentru toata lumea.
 */
object Updater {
    private const val API = "https://api.github.com/repos/papura-octavian/Biblion/releases/latest"
    private const val STABLE_APK = "https://github.com/papura-octavian/Biblion/releases/latest/download/Biblion.apk"

    fun installedVersion(ctx: Context): String =
        runCatching { ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName }.getOrNull() ?: "0"

    /** Build-urile de test (Android Studio) au versiunea 1.0.0 si alta semnatura: nu le deranjam la pornire. */
    fun isDebugBuild(ctx: Context): Boolean = (ctx.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0

    /**
     * Ultimul release, daca e mai nou decat versiunea instalata; null daca ai deja ultima versiune.
     * Arunca exceptie daca nu e internet sau GitHub nu raspunde (atunci se reincearca alta data).
     */
    suspend fun check(ctx: Context): Release? = withContext(Dispatchers.IO) {
        val c = (URL(API).openConnection() as HttpURLConnection).apply {
            connectTimeout = 8000
            readTimeout = 8000
            setRequestProperty("Accept", "application/vnd.github+json")
            setRequestProperty("User-Agent", "Biblion-Android")
        }
        try {
            if (c.responseCode != 200) error("GitHub a răspuns ${c.responseCode}")
            val j = JSONObject(c.inputStream.bufferedReader().use { it.readText() })
            val version = j.optString("tag_name").removePrefix("v")
            if (!isNewer(version, installedVersion(ctx))) return@withContext null
            val assets = j.optJSONArray("assets")
            var url = STABLE_APK
            for (i in 0 until (assets?.length() ?: 0)) {
                val a = assets!!.getJSONObject(i)
                if (a.optString("name") == "Biblion.apk") url = a.optString("browser_download_url", url)
            }
            Release(version, notes(j.optString("body")), url)
        } finally {
            c.disconnect()
        }
    }

    /** Din textul release-ului pastram doar lista „Ce e nou”. */
    private fun notes(body: String): String =
        body.substringAfter("Ce e nou:", "").lines().map { it.trim() }.filter { it.startsWith("- ") }
            .take(8).joinToString("\n") { "• " + it.removePrefix("- ") }

    fun isNewer(remote: String, local: String): Boolean {
        fun parts(v: String) = v.split('.').map { p -> p.takeWhile { it.isDigit() }.toIntOrNull() ?: 0 }
        val r = parts(remote)
        val l = parts(local)
        if (r.all { it == 0 }) return false
        for (i in 0 until maxOf(r.size, l.size)) {
            val a = r.getOrElse(i) { 0 }
            val b = l.getOrElse(i) { 0 }
            if (a != b) return a > b
        }
        return false
    }

    private fun apkFile(ctx: Context) = File(File(ctx.cacheDir, "updates").apply { mkdirs() }, "Biblion.apk")

    /** Descarca APK-ul in cache; onProgress primeste 0..1 (sau -1 daca nu se stie marimea). */
    suspend fun download(ctx: Context, release: Release, onProgress: (Float) -> Unit): File = withContext(Dispatchers.IO) {
        val out = apkFile(ctx)
        val tmp = File(out.parentFile, "Biblion.apk.part")
        var url = URL(release.apkUrl)
        // GitHub trimite mai departe (302) spre serverul cu fisiere; urmam manual, maxim 5 pasi
        repeat(5) {
            val c = (url.openConnection() as HttpURLConnection).apply {
                connectTimeout = 10000
                readTimeout = 20000
                instanceFollowRedirects = false
                setRequestProperty("User-Agent", "Biblion-Android")
            }
            try {
                when (c.responseCode) {
                    in 300..399 -> {
                        val next = URL(url, c.getHeaderField("Location") ?: error("redirect fără adresă"))
                        require(next.protocol == "https") { "adresă nesigură" }
                        url = next
                        return@repeat
                    }
                    200 -> {
                        val total = c.contentLengthLong
                        var done = 0L
                        var shown = -1
                        c.inputStream.use { input ->
                            tmp.outputStream().use { o ->
                                val buf = ByteArray(64 * 1024)
                                while (true) {
                                    ensureActive() // „Renunță” opreste descarcarea
                                    val n = input.read(buf)
                                    if (n < 0) break
                                    o.write(buf, 0, n)
                                    done += n
                                    // bara se actualizeaza doar cand se schimba procentul
                                    val pct = if (total > 0) (done * 100 / total).toInt() else -1
                                    if (pct != shown) { shown = pct; onProgress(if (pct < 0) -1f else pct / 100f) }
                                }
                            }
                        }
                        if (total > 0 && done != total) error("descărcare incompletă")
                        out.delete()
                        tmp.renameTo(out)
                        return@withContext out
                    }
                    else -> error("GitHub a răspuns ${c.responseCode}")
                }
            } finally {
                c.disconnect()
            }
        }
        error("prea multe redirecționări")
    }

    /** Android cere o singura data voie ca Biblion sa instaleze aplicatii. */
    fun canInstall(ctx: Context): Boolean =
        Build.VERSION.SDK_INT < Build.VERSION_CODES.O || ctx.packageManager.canRequestPackageInstalls()

    fun openInstallPermission(ctx: Context) {
        ctx.startActivity(
            Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${ctx.packageName}"))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
        )
    }

    /** Deschide ecranul Android „Actualizezi aplicația?”. Progresul ramane, semnatura e aceeasi. */
    fun install(ctx: Context, apk: File) {
        val uri = FileProvider.getUriForFile(ctx, "${ctx.packageName}.updates", apk)
        ctx.startActivity(
            Intent(Intent.ACTION_VIEW)
                .setDataAndType(uri, "application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK),
        )
    }

    /** Sterge un APK descarcat inainte (dupa ce actualizarea s-a instalat nu mai e nevoie de el). */
    fun cleanup(ctx: Context) {
        File(ctx.cacheDir, "updates").listFiles()?.forEach { it.delete() }
    }
}

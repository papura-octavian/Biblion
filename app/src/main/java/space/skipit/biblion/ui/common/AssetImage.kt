package space.skipit.biblion.ui.common

import android.content.Context
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Pozele cuvintelor din assets/img (WebP), cu un cache mic in memorie. */
object WordImages {
    private val cache = LruCache<String, ImageBitmap>(48)
    private var available: Set<String>? = null

    fun has(context: Context, file: String?): Boolean {
        if (file == null) return false
        val set = available ?: (context.assets.list("img")?.toSet() ?: emptySet()).also { available = it }
        return file in set
    }

    fun load(context: Context, file: String): ImageBitmap? {
        cache.get(file)?.let { return it }
        return runCatching {
            context.assets.open("img/$file").use { BitmapFactory.decodeStream(it) }?.asImageBitmap()
        }.getOrNull()?.also { cache.put(file, it) }
    }
}

/** O poza din assets/img; pana se incarca, un fundal neutru de aceeasi marime. */
@Composable
fun AssetImage(file: String, modifier: Modifier = Modifier, description: String? = null) {
    val ctx = LocalContext.current
    val bmp by produceState<ImageBitmap?>(null, file) {
        value = withContext(Dispatchers.IO) { WordImages.load(ctx, file) }
    }
    val b = bmp
    if (b != null) {
        Image(b, contentDescription = description, contentScale = ContentScale.Crop, modifier = modifier)
    } else {
        Box(modifier.background(MaterialTheme.colorScheme.surfaceVariant))
    }
}

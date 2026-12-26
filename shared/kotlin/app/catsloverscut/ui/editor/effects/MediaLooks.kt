package app.catsloverscut.ui.editor.effects

import android.content.Context
import android.net.Uri
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import app.catsloverscut.effects.MediaLook
import app.catsloverscut.effects.mediaLook
import app.catsloverscut.effects.screenFromName
import app.catsloverscut.library.openableUri
import app.catsloverscut.media.decodePicture
import app.catsloverscut.model.MediaFill
import app.catsloverscut.ui.editor.videoFrameSample
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.concurrent.ConcurrentHashMap

private val looks = ConcurrentHashMap<String, MediaLook>()

internal fun knownLook(media: MediaFill): MediaLook? = looks[lookKey(media)]

internal suspend fun mediaLookOf(context: Context, media: MediaFill): MediaLook {
    looks[lookKey(media)]?.let { return it }
    val image = try {
        if (media.video) videoFrameSample(context, media.uri, media.inTime * 1000L + 300_000L)
        else withContext(Dispatchers.IO) { smallPicture(context, media.uri) }
    } catch (e: CancellationException) { throw e } catch (_: Exception) { null }
    val seen = image?.let { val pixels = IntArray(it.width * it.height); it.readPixels(pixels); mediaLook(pixels, it.width, it.height) } ?: MediaLook()
    val look = if (seen.screen == null) seen.copy(screen = screenFromName(media.uri)) else seen
    if (looks.size > 256) looks.clear()
    looks[lookKey(media)] = look
    return look
}

private fun lookKey(media: MediaFill) = "${media.uri}#${media.inTime}"

private fun smallPicture(context: Context, uri: String): ImageBitmap? =
    decodePicture(context.contentResolver, Uri.parse(openableUri(uri)), 160)?.asImageBitmap()

package app.catsloverscut.platform

import app.catsloverscut.export.ExportError
import app.catsloverscut.R
import app.catsloverscut.i18n.txt
import app.catsloverscut.media.MediaEngine
import app.catsloverscut.tools.VideoJob
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import java.io.File

fun makeProxyOnDesktop(uri: String, out: File, width: Int, height: Int, bitrate: Int, durationUs: Long, cancelled: () -> Boolean, progress: (Float) -> Unit): Boolean {
    val input = android.net.Uri.parse(uri).toFile() ?: throw java.io.FileNotFoundException(uri)
    return try {
        MediaEngine.current.compress(input, VideoJob(width, height, 0, bitrate, 0, false, 0, proxy = true), false, durationUs, out, 0, 0, progress) { !cancelled() }
        true
    } catch (_: java.util.concurrent.CancellationException) { false }
}

suspend fun compressVideoOnDesktop(uri: String, job: VideoJob, audio: Boolean, durationUs: Long, out: File, progress: (Float) -> Unit, startUs: Long = 0, endUs: Long = 0) = withContext(Dispatchers.IO) {
    val input = android.net.Uri.parse(uri).toFile() ?: throw ExportError(txt(R.string.compress_unreadable))
    val context = currentCoroutineContext()
    MediaEngine.current.compress(input, job, audio, durationUs, out, startUs, endUs, progress) { context.isActive }
}

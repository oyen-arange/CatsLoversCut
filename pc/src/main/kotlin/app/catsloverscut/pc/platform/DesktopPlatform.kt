package app.catsloverscut.pc.platform

import java.awt.Frame
import java.awt.Window
import java.io.File

object DesktopPlatform {
    val windows = app.catsloverscut.desk.DeskOs.windows
    val mac = app.catsloverscut.desk.DeskOs.mac
    val dataDir: File get() = app.catsloverscut.desk.DeskOs.dataDir
    fun assets(): File = System.getProperty("am.assets")?.let(::File) ?: File(System.getProperty("compose.application.resources.dir"), "assets")
    fun nativeLibrary(): String = System.getProperty("am.native") ?: File(System.getProperty("compose.application.resources.dir"), app.catsloverscut.desk.DeskOs.nativeName).absolutePath
    fun title(window: Window, file: File?) {
        if (mac) (window as? javax.swing.JFrame)?.rootPane?.putClientProperty("Window.documentFile", file)
        (window as? Frame)?.title = file?.nameWithoutExtension?.let { "$it - CatsLoversCut" } ?: "CatsLoversCut"
    }
}

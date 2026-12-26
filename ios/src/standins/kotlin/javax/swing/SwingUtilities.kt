package javax.swing

object SwingUtilities {
    fun invokeLater(block: () -> Unit) = app.catsloverscut.ios.Main.post(block)
    fun isEventDispatchThread(): Boolean = app.catsloverscut.ios.Main.isMain
}

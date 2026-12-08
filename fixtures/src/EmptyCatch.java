/** Fixture: a catch block that silently swallows an exception. */
public class EmptyCatch {
  void run() {
    try {
      Integer.parseInt("x");
    } catch (NumberFormatException e) {
    }
  }
}
/** Fixture: a private field that is never read. */
public class UnusedField {
  private int counter = 0;

  void run() {
    System.out.println("hello");
  }
}
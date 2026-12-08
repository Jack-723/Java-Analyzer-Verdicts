/** Fixture: a null check joined with the wrong boolean operator. */
public class BrokenNullCheck {
  boolean hasText(String value) {
    return value != null || value.length() > 0;
  }
}
/** Fixture: no deliberate defects. Should produce no findings. */
public class Clean {
  private final String name;

  Clean(String name) {
    this.name = name;
  }

  String getName() {
    return name;
  }
}
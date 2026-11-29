package designs.catalog;

import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/catalog/notes")
class Notes {
    record Note(String slug, String note) {}
    private final JdbcClient jdbc;
    Notes(JdbcClient jdbc) { this.jdbc = jdbc; }

    @PutMapping("/{slug}")
    ResponseEntity<?> edit(@PathVariable String slug, @RequestBody Map<String, Object> body) {
        if (body.size() != 1 || !(body.get("note") instanceof String note)
                || note.codePointCount(0, note.length()) > 240) return invalid();
        jdbc.sql("MERGE INTO catalog_notes(slug, note) KEY(slug) VALUES (:slug, :note)")
                .param("slug", slug).param("note", note).update();
        return ResponseEntity.ok(new Note(slug, note));
    }

    @GetMapping
    List<Note> search(@RequestParam(defaultValue = "") String q, @RequestParam(defaultValue = "") String after) {
        return jdbc.sql("SELECT slug, note FROM catalog_notes WHERE slug > :after AND LOCATE(:q, note) > 0 "
                + "ORDER BY slug FETCH FIRST 20 ROWS ONLY")
                .param("q", q).param("after", after).query(Note.class).list();
    }

    @GetMapping("/{slug}")
    ResponseEntity<?> read(@PathVariable String slug) {
        var note = jdbc.sql("SELECT slug, note FROM catalog_notes WHERE slug=:slug")
                .param("slug", slug).query(Note.class).optional();
        if (note.isEmpty()) return ResponseEntity.status(404).body(Map.of("code", "unknown_note"));
        return ResponseEntity.ok(note.get());
    }

    @DeleteMapping("/{slug}")
    ResponseEntity<Void> delete(@PathVariable String slug) {
        jdbc.sql("DELETE FROM catalog_notes WHERE slug=:slug").param("slug", slug).update();
        return ResponseEntity.noContent().build();
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    ResponseEntity<?> invalid() { return ResponseEntity.badRequest().body(Map.of("code", "invalid_request")); }
}

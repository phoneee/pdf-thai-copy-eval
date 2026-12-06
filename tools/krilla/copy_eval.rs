// Copy-fidelity producer: one corpus line per baseline, one font per PDF.
//   cargo run --release --example copy_eval -- <out.pdf> <font> <corpus.txt> [default|a2b|a2u]
// Layout matches the other producers: 900x1000pt page, 40pt margin,
// 16pt text, 36pt baseline step, 25 lines per page.
use krilla::configure::{Archival, ConfigurationBuilder};
use krilla::geom::Point;
use krilla::page::PageSettings;
use krilla::text::{Font, TextDirection};
use krilla::{Document, SerializeSettings};

const PAGE_W: f32 = 900.0;
const PAGE_H: f32 = 1000.0;
const MARGIN: f32 = 40.0;
const SIZE: f32 = 16.0;
const STEP: f32 = 36.0;
const LINES_PER_PAGE: usize = 25;

fn settings(mode: &str) -> SerializeSettings {
    let archival = match mode {
        "default" => return SerializeSettings::default(),
        "a2b" => Archival::A2_B,
        "a2u" => Archival::A2_U,
        other => {
            eprintln!("unknown mode {other}; expected default, a2b or a2u");
            std::process::exit(2);
        }
    };
    let configuration = ConfigurationBuilder::new()
        .with_archival_validator(archival)
        .finish()
        .expect("valid configuration");
    SerializeSettings { configuration, ..SerializeSettings::default() }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (out, font_path, corpus, mode) = match args.as_slice() {
        [_, o, f, c] => (o, f, c, "default"),
        [_, o, f, c, m] => (o, f, c, m.as_str()),
        _ => {
            eprintln!("usage: copy_eval <out.pdf> <font> <corpus.txt> [default|a2b|a2u]");
            std::process::exit(2);
        }
    };
    let data = std::fs::read(font_path).expect("read font");
    let font = Font::new(data.into(), 0).expect("parse font");
    let text = std::fs::read_to_string(corpus).expect("read corpus");
    let lines: Vec<&str> = text.lines().filter(|l| !l.is_empty()).collect();

    let mut doc = Document::new_with(settings(mode));
    for chunk in lines.chunks(LINES_PER_PAGE) {
        let mut page = doc.start_page_with(PageSettings::from_wh(PAGE_W, PAGE_H).unwrap());
        let mut surface = page.surface();
        for (i, line) in chunk.iter().enumerate() {
            let y = MARGIN + SIZE + STEP * i as f32;
            surface.draw_text(Point::from_xy(MARGIN, y), font.clone(), SIZE, line, false, TextDirection::Auto);
        }
        surface.finish();
        page.finish();
    }
    match doc.finish() {
        Ok(pdf) => std::fs::write(out, pdf).expect("write pdf"),
        Err(e) => {
            eprintln!("krilla refused to write the PDF: {e:?}");
            std::process::exit(1);
        }
    }
}

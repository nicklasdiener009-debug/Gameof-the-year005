use ff_server::program;
use std::process::ExitCode;

fn main() -> ExitCode {
    let words: Vec<String> = std::env::args().skip(1).collect();
    match program::main(&words) {
        Ok(()) => ExitCode::SUCCESS,
        Err(program::Failed(code, why)) => {
            eprintln!("{why}");
            ExitCode::from(code)
        }
    }
}

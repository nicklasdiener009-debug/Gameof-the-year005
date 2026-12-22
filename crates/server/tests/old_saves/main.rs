mod play;
use ff_content::Content;
#[test]
#[ignore]
fn record_a_save() {
    let c = || Content::load(std::path::Path::new("../../content/data")).unwrap();
    let (s, _) = play::play(c);
    println!("{} {:?}", s.game.world.step(), s.game.world.imbalance());
}

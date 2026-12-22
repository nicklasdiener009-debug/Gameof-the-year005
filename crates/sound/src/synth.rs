//! Makes samples from the text of a sound: ringing, noise, grains, creaking. No recordings.

use crate::{Dice, RATE};
use serde_json::Value;
use std::f32::consts::TAU;

/// One layer after the other. A loop has no beginning: what goes over its end goes on at its start.
pub fn make(text: &Value, seed: u64) -> Result<Vec<f32>, String> {
    let mut dice = Dice(seed);
    let length = (number(text, "seconds", 0.0) * RATE as f32) as usize;
    if !(100..=RATE * 20).contains(&length) {
        return Err("a sound lasts between a moment and 20 seconds".into());
    }
    let looped = text["loop"] == true;
    let mut all = vec![0.0; length];
    for layer in text["layers"].as_array().ok_or("no layers")? {
        let mut one = vec![0.0; length];
        let start = (number(layer, "at", 0.0) * RATE as f32) as usize % length;
        let made = draw(layer, if looped { length } else { length - start }, looped, &mut dice)?;
        for (i, x) in made.into_iter().enumerate() {
            one[(start + i) % length] += x;
        }
        let peak = one.iter().fold(1e-9, |p: f32, x| p.max(x.abs()));
        let amp = number(layer, "amp", 1.0) / peak;
        all.iter_mut().zip(one).for_each(|(a, x)| *a += x * amp);
    }
    if !looped {
        let end = (RATE / 80).min(length);
        for i in 0..end {
            all[length - 1 - i] *= i as f32 / end as f32;
        }
    }
    level(&mut all, number(text, "level", -20.0), looped);
    Ok(all)
}

/// Brings the loudest twentieth of a second, or a whole loop, to this many decibels.
fn level(all: &mut [f32], decibels: f32, looped: bool) {
    let mean = all.iter().sum::<f32>() / all.len() as f32;
    all.iter_mut().for_each(|x| *x -= mean);
    let part = if looped { all.len() } else { RATE / 20 };
    let power = |p: &[f32]| p.iter().map(|x| x * x).sum::<f32>() / part as f32;
    let loudest = all.chunks(part).map(power).fold(1e-12, f32::max).sqrt();
    let gain = 10f32.powf(decibels / 20.0) / loudest;
    // Bends the highest points round instead of cutting them off.
    all.iter_mut().for_each(|x| *x = 0.95 * (*x * gain / 0.95).tanh());
}

fn number(from: &Value, key: &str, otherwise: f32) -> f32 {
    from[key].as_f64().map_or(otherwise, |n| n as f32)
}

fn pair(from: &Value) -> Option<[f32; 2]> {
    Some([from[0].as_f64()? as f32, from[1].as_f64()? as f32])
}

fn draw(layer: &Value, length: usize, looped: bool, dice: &mut Dice) -> Result<Vec<f32>, String> {
    let time = |i: usize| i as f32 / RATE as f32;
    let decay = number(layer, "decay", 0.05);
    let attack = number(layer, "attack", 0.001);
    if let Some(rings) = layer["ring"].as_array() {
        let mut out = vec![0.0; length];
        let detune = number(layer, "detune", 0.01);
        for ring in rings {
            let [pitch, lasts] = pair(ring).ok_or("a ring is [pitch, seconds, loudness]")?;
            let amp = ring[2].as_f64().unwrap_or(1.0) as f32;
            let (pitch, from) = (pitch * dice.between(1.0 - detune, 1.0 + detune), dice.between(0.0, TAU));
            for (i, x) in out.iter_mut().enumerate().take((lasts * 9.0 * RATE as f32) as usize) {
                let t = time(i);
                *x += amp * (t / attack).min(1.0) * (-t / lasts).exp() * (TAU * pitch * t + from).sin();
            }
        }
        return Ok(out);
    }
    if let Some([low, high]) = pair(&layer["noise"]) {
        let mut out: Vec<f32> = (0..length).map(|_| dice.bell()).collect();
        band(&mut out, |_| (low, high), looped);
        if looped {
            // Swells a whole number of times.
            let (times, depth) = pair(&layer["swell"]).map_or((0.0, 0.0), |s| (s[0].round(), s[1]));
            let from = dice.between(0.0, TAU);
            for (i, x) in out.iter_mut().enumerate() {
                *x *= 1.0 - depth * (0.5 + 0.5 * (TAU * times * i as f32 / length as f32 + from).sin());
            }
        } else {
            out.iter_mut().enumerate().for_each(|(i, x)| *x *= (time(i) / attack).min(1.0) * (-time(i) / decay).exp());
        }
        return Ok(out);
    }
    if let Some(count) = layer["grains"].as_u64() {
        let [low, high] = pair(&layer["pitch"]).ok_or("grains need a pitch")?;
        let (around, spread) = (number(layer, "around", 0.0), number(layer, "spread", 0.05));
        let mut out = vec![0.0; length];
        for _ in 0..count {
            let when = if looped { dice.share() * time(length) } else { (around + spread * dice.bell()).abs() };
            let pitch = low * (high / low).powf(dice.share());
            let (amp, from, first) = (dice.share().powi(3), dice.between(0.0, TAU), (when * RATE as f32) as usize);
            for i in 0..(decay * 8.0 * RATE as f32) as usize {
                let at = first + i;
                if at >= length && !looped {
                    break;
                }
                let t = time(i);
                out[at % length] += amp * (t / 0.0003).min(1.0) * (-t / decay).exp() * (TAU * pitch * t + from).sin();
            }
        }
        return Ok(out);
    }
    // Something heavy through the air: a band of noise that rises and falls.
    if let Some([low, high]) = pair(&layer["whoosh"]) {
        let (peak, width) = (number(layer, "peak", 0.2), number(layer, "width", 0.08));
        let near = |i: usize| (-((time(i) - peak) / width).powi(2)).exp();
        let mut out: Vec<f32> = (0..length).map(|_| dice.bell()).collect();
        band(
            &mut out,
            |i| {
                let middle = low + (high - low) * near(i);
                (middle * 0.7, middle * 1.4)
            },
            false,
        );
        out.iter_mut().enumerate().for_each(|(i, x)| *x *= near(i));
        return Ok(out);
    }
    // Wood or iron that sticks and slips: small knocks, faster or slower towards the end.
    if let Some([first, last]) = pair(&layer["creak"]) {
        let [low, high] = pair(&layer["band"]).unwrap_or([250.0, 1400.0]);
        let lasts = number(layer, "lasts", 0.7);
        let (mut out, mut turn) = (vec![0.0; length], 0.0);
        for (i, x) in out.iter_mut().enumerate().take((lasts * RATE as f32) as usize) {
            let share = time(i) / lasts;
            let pitch = (first + (last - first) * share) * (1.0 + 0.2 * (TAU * 3.1 * time(i)).sin());
            turn += pitch / RATE as f32;
            if turn >= 1.0 {
                turn -= 1.0;
                *x = dice.between(0.6, 1.0) * (share * std::f32::consts::PI).sin().max(0.0).powf(1.5);
            }
        }
        band(&mut out, |_| (low, high), looped);
        return Ok(out);
    }
    Err(format!("a layer of no known kind: {layer}"))
}

/// Lets through what lies between two pitches, which may move.
fn band(x: &mut [f32], edges: impl Fn(usize) -> (f32, f32), looped: bool) {
    let (mut low, mut high) = (Filter::default(), Filter::default());
    // A loop goes round once before it counts, so that its end fits its start.
    for round in 0..=usize::from(looped) {
        let last = round == usize::from(looped);
        for (i, x) in x.iter_mut().enumerate() {
            if i % 32 == 0 {
                let (l, h) = edges(i);
                low.set(l);
                high.set(h);
            }
            let y = high.step(low.step(*x).1).0;
            if last {
                *x = y;
            }
        }
    }
}

/// A state variable filter: gives what lies below and above its pitch.
#[derive(Clone, Copy, Default)]
struct Filter {
    g: f32,
    a: [f32; 2],
}

impl Filter {
    fn set(&mut self, pitch: f32) {
        self.g = (std::f32::consts::PI * (pitch / RATE as f32).clamp(0.0001, 0.47)).tan();
    }

    fn step(&mut self, x: f32) -> (f32, f32) {
        let k = std::f32::consts::SQRT_2;
        let h = (x - (k + self.g) * self.a[0] - self.a[1]) / (1.0 + self.g * (self.g + k));
        let b = self.g * h + self.a[0];
        let l = self.g * b + self.a[1];
        self.a = [self.g * h + b, self.g * b + l];
        (l, h)
    }
}

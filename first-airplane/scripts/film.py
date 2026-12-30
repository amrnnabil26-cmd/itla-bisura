"""Single source for the film: shots, narration, captions. Writes facts.json, script.md, shots.json"""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get('MASTER', '')
# id, start, duration, on-screen card, narration as spoken, narration as captioned (digits)
S = [
(1, 0, 3, "120 feet. 12 seconds.", "One hundred and twenty feet.|Twelve seconds.", "120 feet.|12 seconds."),
(2, 3, 7, "Kill Devil Hills, North Carolina. December 1903.", "That was the whole first flight.|Everything since is|the same trick, done longer.", "That was the whole first flight.|Everything since is|the same trick, done longer."),
(3, 10, 10, "No engine light enough existed. So they built one.", "In nineteen oh three, two brothers|who repaired bicycles in Dayton, Ohio,|decided the engine|would be the easy part.|There was no engine.", "In 1903, two brothers|who repaired bicycles in Dayton, Ohio,|decided the engine|would be the easy part.|There was no engine."),
(4, 20, 10, "Charlie Taylor. Six weeks. 12 horsepower.", "Nothing on the market|was light enough.|Their mechanic, Charlie Taylor,|built one in six weeks.|Four cylinders. Twelve horsepower.", "Nothing on the market|was light enough.|Their mechanic, Charlie Taylor,|built one in 6 weeks.|4 cylinders. 12 horsepower."),
(5, 30, 10, "40 ft 4 in wingspan. 21 ft 1 in long.", "The wings came first.|Spruce for every straight piece.|Forty feet four inches across.|The whole machine,|twenty one feet one inch long.", "The wings came first.|Spruce for every straight piece.|40 feet 4 inches across.|The whole machine,|21 feet 1 inch long."),
(6, 40, 8, "510 square feet of wing. Curved ribs of ash.", "The curves were ash,|bent into ribs,|with a shallow camber|of one in twenty.", "The curves were ash,|bent into ribs,|with a shallow camber|of 1 in 20."),
(7, 48, 10, "Unbleached cotton muslin, sealed with paraffin.", "Then muslin. Ordinary cotton,|stitched to every rib,|sealed with paraffin|the way the boatmen sealed sails.", "Then muslin. Ordinary cotton,|stitched to every rib,|sealed with paraffin|the way the boatmen sealed sails."),
(8, 58, 8, "12 hp at 1,025 rpm. 180 lb.", "The engine sat right|of the centre line.|The pilot lay left of it,|face down, to balance it.", "The engine sat right|of the centre line.|The pilot lay left of it,|face down, to balance it."),
(9, 66, 10, "One chain crossed. Two propellers turning opposite ways.", "Bicycle technology did the rest.|Chain and sprockets,|one chain crossed over,|so the two propellers|turned opposite ways.", "Bicycle technology did the rest.|Chain and sprockets,|one chain crossed over,|so the two propellers|turned opposite ways."),
(10, 76, 10, "8 ft 6 in each. Cut to a shape from their own wind tunnel.", "Eight foot six across,|three layers of spruce,|cut to a shape|from their own wind tunnel.|The tips were wrapped in canvas.", "8 ft 6 in across,|3 layers of spruce,|cut to a shape|from their own wind tunnel.|The tips were wrapped in canvas."),
(11, 86, 12, "Hips warp the wings. The same wires turn the rudder. Three axes.", "This is the invention.|He swings his hips,|wires twist the wings,|and the same wires swing the rudder.|Bank and turn, together.|The elevator in front sets the climb.", "This is the invention.|He swings his hips,|wires twist the wings,|and the same wires swing the rudder.|Bank and turn, together.|The elevator in front sets the climb."),
(12, 98, 8, "60 feet of 2x4. No wheels, no runway.", "No wheels. Sixty feet of timber,|a dolly on bicycle hubs,|and a wire holding it back.", "No wheels. 60 feet of timber,|a dolly on bicycle hubs,|and a wire holding it back."),
(13, 106, 8, "December 17, 1903. Wind 20 to 27 mph. Freezing.", "Wilbur had won the toss|three days earlier,|and stalled after a hundred and five feet.|They repaired it.", "Wilbur had won the toss|3 days earlier,|and stalled after 105 feet.|They repaired it."),
(14, 114, 8, "10:35 a.m. 12 seconds. 120 feet.", "At ten thirty five, Orville flew.|Twelve seconds. A hundred and twenty feet.|His brother ran beside him.", "At 10:35, Orville flew.|12 seconds. 120 feet.|His brother ran beside him."),
(15, 122, 6, "175 ft. 200 ft. Then 852 ft in 59 seconds.", "Then Wilbur. Eight hundred and fifty two feet,|in fifty nine seconds.", "Then Wilbur. 852 feet,|in 59 seconds."),
(16, 128, 6, "It never flew again.", "Minutes later a gust|rolled it over.|It never flew again.", "Minutes later a gust|rolled it over.|It never flew again."),
(17, 134, 5, "Four flights. Longest, 59 seconds.", "The telegram home said fifty seven seconds.|It was fifty nine.", "The telegram home said 57 seconds.|It was 59."),
(18, 139, 4, "Smithsonian National Air and Space Museum. A piece of its wing fabric flew on Mars in 2021.", "Now in the Smithsonian.|A piece flew on Mars.", "Now in the Smithsonian.|A piece flew on Mars."),
]
FACTS = {k: dict(imperial=i, metric=m) for k, i, m in [
 ('wingspan', '40 ft 4 in', '12.29 m'), ('wingspan_extra_right', '4 in', '10 cm'), ('length', '21 ft 1 in', '6.43 m'), ('height', '9 ft 4 in', '2.85 m'),
 ('wing_area', '510 sq ft', '47.4 sq m'), ('chord', '6 ft 6 in', None), ('camber', '1 in 20', None), ('anhedral', '10 in', '25 cm'), ('gap', '6 ft 2 in', '1.89 m'),
 ('elevator_area', '48 sq ft', None), ('rudder_area', '21 sq ft', None), ('empty_weight', '605 lb', '274 kg'), ('loaded_weight', '750 lb', '341 kg'), ('pilot_weight', '145 lb', '66 kg'),
 ('wire', '15 gauge', None), ('cylinders', '4', None), ('power', '12 hp', '8.9 kW'), ('engine_rpm', '1,025 rpm', None), ('bore_stroke', '4 in', None), ('displacement', '201 cu in', '3.3 L'),
 ('engine_weight', '180 lb', '82 kg'), ('engine_build', '6 weeks', None), ('propellers', '2', None), ('propeller_diameter', '8 ft 6 in', '2.59 m'), ('propeller_spacing', '10 ft', None), ('laminations', '3', None), ('airfoil', 'No. 9', None),
 ('reduction', '23 to 8', None), ('propeller_rpm', '350 rpm', None), ('axes', '3', None), ('rail', '60 ft of 2x4', '18 m'), ('date', 'December 17, 1903', None), ('wind', '20 to 27 mph', None),
 ('flight1', '10:35 a.m., 12 seconds, 120 ft, 10 ft up, 6.8 mph ground, 34 mph air', '37 m, 3 m up'), ('flight2', '175 ft, 12 seconds', '53 m'), ('flight3', '200 ft, 15 seconds, 12 to 14 ft up', '61 m'),
 ('flight4', '852 ft, 59 seconds', '260 m'), ('telegram_error', '57 seconds', None), ('attempt_dec_14', '105 ft, 3.5 seconds, December 14, 3 days earlier', None), ('flights', '4', None)]}
FACTS['mars_swatch'] = dict(imperial='2021', metric=None, note='Not in the locked sheet (section 3); comes from the on-screen card given for shot 18')
# which version of each shot is in the film, and why the earlier ones were dropped
ACCEPTED = {i: dict(version=1, note='') for i in range(1, 19)}
ACCEPTED.update({1: dict(version=2, note='v1 moving layer had beaded struts'), 10: dict(version=2, note='v1 in-betweens ignored the camera move'), 11: dict(version=2, note='v1 in-betweens ghosted'), 12: dict(version=2, note='v1 in-betweens ignored the camera move'),
 13: dict(version=3, note='v1 faces looked like dolls; v2 had a sliver of face at the right edge'), 14: dict(version=2, note='v1 moving layer had beaded struts'), 16: dict(version=2, note='v1 sand read as fog; roll now rendered on every frame')})
if __name__ == '__main__':
    assert abs(sum(s[2] for s in S) - 143) < .5 and all(a[1] + a[2] == b[1] for a, b in zip(S, S[1:]))
    json.dump(FACTS, open(f'{R}/facts.json', 'w'), indent=1)
    old = {s['id']: s for s in json.load(open(f'{R}/shots.json'))} if os.path.exists(f'{R}/shots.json') else {}
    if SRC:
        t = open(SRC).read(); b = re.split(r'\*\*Shot (\d+)\. ', t)[1:]
        for i, x in zip(b[::2], b[1::2]):
            old[int(i)] = dict(image_prompt=re.search(r'Image prompt: "(.*)"', x)[1], camera=re.search(r'Camera: (.*?) Techniques', x)[1], techniques=[int(n) for n in re.search(r'Techniques: ([\d, ]+)', x)[1].split(',')])
    json.dump([dict(id=f'shot_{i:02d}' if 0 else i, start=a, duration=d, image_prompt=old[i]['image_prompt'], camera=old[i]['camera'], techniques=old[i]['techniques'], card=c, narration=n.replace('|', ' '), voice_file=f'voice/line_{i:02d}.m4a', accepted=ACCEPTED[i], seed=dict(cycles=0, grain='frame number')) for i, a, d, c, n, _ in S], open(f'{R}/shots.json', 'w'), indent=1)
    with open(f'{R}/script.md', 'w') as f:
        f.write('# The first airplane: narration\n\n| Shot | Time | Line |\n|---|---|---|\n')
        for i, a, d, c, n, _ in S: f.write(f'| {i} | {a // 60}:{a % 60:02d} | {n.replace("|", " ")} |\n')
    print(sum(len(s[4].replace('|', ' ').split()) for s in S), 'words')

import assert from "node:assert/strict";
import test from "node:test";
import { createInitialState } from "../src/data/seedData.ts";
import { attemptsBody, decodeCloud, mergeCloud, pendingAttempts, restoreCloudQueue } from "../src/lib/cloudProgress.ts";

const revision = "b".repeat(64);
const library = "a".repeat(32);
function fixtures() {
  const local = createInitialState();
  const sense = { ...local.senses[0], id: "cloud-sense", plan_ids: ["19"] };
  const plan = { ...local.plans[0], id: "19" };
  const body = { format: "wordflow-android-progress-1", library_id: library,
    plans: [plan], senses: [sense], occurrences: [], events: [],
    daily_stats: [{ day: "2020-10-01", attempts: 3, correct: 2 }] };
  const { view } = decodeCloud(JSON.stringify(body), `"${revision}"`);
  const synced = mergeCloud(local, "ssh:test", view, revision);
  const event = { ...local.events[0], id: "phone-1", idempotency_key: "android:phone-1", sense_id: sense.id,
    occurrence_id: null, ability: "listen", outcome: "assisted", audio_source: "tts", revealed_text: true };
  return { local, view, synced, event };
}

test("a pull preserves device credentials, local plans and daily history across repeated pulls", () => {
  const { local, view, synced } = fixtures();
  local.settings.sync_token = "local-token";
  local.settings.ai_api_key = "local-ai-key";
  const next = mergeCloud(local, "ssh:test", view, revision);
  assert.equal(next.settings.sync_token, "local-token");
  assert.equal(next.settings.ai_api_key, "local-ai-key");
  assert.equal(next.plans.length, local.plans.length + 1);
  assert.equal(next.active_plan_id, "19");
  assert.deepEqual(pendingAttempts(next, view), { upload: [], unavailable: [] });
  assert.deepEqual(mergeCloud(synced, "ssh:test", view, revision).daily_stats, synced.daily_stats);
  assert.throws(() => decodeCloud(JSON.stringify({ format: "wordflow-study-1" }), revision), /更新/);
  assert.throws(() => decodeCloud(JSON.stringify(view), "invalid-etag"), /版本号/);
});

test("send only pending evidence and reconcile a committed request after a lost response", () => {
  const { view, synced, event } = fixtures();
  synced.events.push({ ...event, sync_token: "must-not-leak", ai_api_key: "must-not-leak" });
  synced.cloud.pending_event_ids.push(event.id);
  const { upload: pending } = pendingAttempts(synced, view);
  assert.equal(pending.length, 1);
  const body = attemptsBody(library, pending);
  assert.ok(!body.includes("must-not-leak"));
  assert.equal(JSON.parse(body).events[0].revealed_text, true);
  assert.equal(JSON.parse(body).library_id, library);
  const confirmed = { ...view, events: [event] };
  assert.deepEqual(pendingAttempts(synced, confirmed), { upload: [], unavailable: [] });
  const after = mergeCloud(synced, "ssh:test", confirmed, revision);
  assert.deepEqual(after.cloud.pending_event_ids, []);
  assert.equal(after.events.filter(e => e.id === event.id).length, 1);
  assert.throws(() => pendingAttempts(synced, { ...confirmed, library_id: "c".repeat(32) }), /学习库/);
  assert.throws(() => pendingAttempts(synced, { ...view, events: [{ ...event, occurrence_id: "4" }] }), /内容不同/);
});

test("never upload a never-sent, undone answer, but propagate undo for an acknowledged answer", () => {
  const { view, synced, event } = fixtures();
  synced.events.push({ ...event, undone: true });
  synced.cloud.pending_event_ids.push(event.id);
  assert.deepEqual(pendingAttempts(synced, view).upload, []);
  assert.deepEqual(pendingAttempts(synced, { ...view, events: [event] }).upload, []);
  synced.cloud.device_event_ids.push(event.id);
  assert.deepEqual(pendingAttempts(synced, { ...view, events: [event] }).upload.map(e => e.undone), [true]);
});

test("a cloud archive or removal defers only the affected attempt and preserves it across pulls", () => {
  const { view, synced, event } = fixtures();
  const active = { ...view.senses[0], id: "other-sense" };
  const accepted = { ...event, id: "phone-2", idempotency_key: "android:phone-2", sense_id: active.id };
  synced.events.push(event, accepted);
  synced.cloud.pending_event_ids.push(event.id, accepted.id);
  for (const unavailableSenses of [[{ ...view.senses[0], archived: true }], []]) {
    const remote = { ...view, senses: [...unavailableSenses, active] };
    const { upload, unavailable } = pendingAttempts(synced, remote);
    assert.deepEqual(upload, [accepted]);
    assert.deepEqual(unavailable, [event.id]);

    const refreshed = { ...remote, events: [accepted] };
    const after = mergeCloud(synced, "ssh:test", refreshed, revision, unavailable);
    assert.deepEqual(after.cloud.pending_event_ids, [event.id]);
    assert.deepEqual(after.events.find(e => e.id === event.id), event);
    assert.deepEqual(pendingAttempts(after, refreshed), { upload: [], unavailable: [event.id] });
    const restored = { ...view, events: [accepted], senses: [...view.senses, active] };
    assert.deepEqual(pendingAttempts(after, restored), { upload: [event], unavailable: [] });
  }
});

test("a new phone can import pending evidence, but cannot take ownership of another phone's cloud undo", () => {
  const { view, synced, event } = fixtures();
  const acknowledged = { ...event, id: "phone-2", idempotency_key: "android:phone-2" };
  synced.events.push(event, { ...acknowledged, undone: true });
  synced.cloud.event_ids.push(acknowledged.id);
  synced.cloud.pending_event_ids.push(event.id, acknowledged.id);
  synced.cloud.device_event_ids.push(event.id, acknowledged.id);

  const imported = restoreCloudQueue(synced);
  assert.equal(imported.skippedUndos, 1);
  assert.deepEqual(imported.cloud.pending_event_ids, [event.id]);
  assert.deepEqual(imported.cloud.device_event_ids, []);
  const next = { ...synced, cloud: imported.cloud };
  assert.deepEqual(pendingAttempts(next, { ...view, events: [acknowledged] }).upload, [event]);
  assert.deepEqual(pendingAttempts(next, { ...view, events: [acknowledged, event] }).upload, []);

  const originalDevice = restoreCloudQueue(synced, synced.cloud);
  assert.equal(originalDevice.skippedUndos, 0);
  assert.deepEqual(originalDevice.cloud.pending_event_ids, [event.id, acknowledged.id]);
});

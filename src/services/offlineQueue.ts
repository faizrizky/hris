// Antrean check-in yang dibuat saat tidak ada sinyal. Disimpan di perangkat
// sampai berhasil dikirim; tiap item membawa jam terpercaya saat ditekan.

import AsyncStorage from "@react-native-async-storage/async-storage";

const KEY = "hris.checkinQueue";

export interface QueueItem {
  owner?: string; // "site|karyawan" pembuatnya; item lama tanpa owner ikut pengguna yang sedang masuk
  clientId: string; // kunci unik: server tidak membuat check-in dobel
  logType: "IN" | "OUT";
  capturedMs: number; // jam terpercaya saat ditekan (epoch UTC ms); 0 bila tidak
  deviceMs: number; // jam dinding HP saat ditekan
  trusted: boolean;
  anchorAgeS: number;
  faceVec?: number[]; // embedding wajah saat check-in; server mencocokkannya
  spoof?: { mean: number; scores: number[] }; // skor anti-spoofing (mode bayangan)
  lokasi?: {
    lat: number;
    lng: number;
    accuracyM: number;
    gpsMs: number;
    mocked: boolean;
  };
}

type Listener = (count: number) => void;
const listeners = new Set<Listener>();
let cache: QueueItem[] | null = null;
let owner: string | null = null;

// Antrean milik pengguna lain di HP yang sama tidak boleh terlihat apalagi terkirim.
const mine = (list: QueueItem[]) =>
  owner ? list.filter((x) => !x.owner || x.owner === owner) : [];

// Hanya penolakan atas isi data yang permanen. Sesi habis, langganan nonaktif, atau
// server sibuk dicoba lagi nanti supaya absen yang sah tidak terhapus.
export const isPermanentRejection = (status: number) =>
  status === 400 || status === 409 || status === 417;

export async function setQueueOwner(next: string | null): Promise<void> {
  owner = next;
  const count = await getQueueCount();
  listeners.forEach((p) => p(count));
}

async function readQueue(): Promise<QueueItem[]> {
  if (cache) return cache;
  try {
    const raw = await AsyncStorage.getItem(KEY);
    cache = raw ? (JSON.parse(raw) as QueueItem[]) : [];
  } catch {
    cache = [];
  }
  return cache;
}

async function save(list: QueueItem[]): Promise<void> {
  cache = list;
  try {
    await AsyncStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    // Tetap ada di memori selama aplikasi hidup.
  }
  listeners.forEach((p) => p(mine(list).length));
}

export const getQueue = async () => mine(await readQueue());

export async function getQueueCount(): Promise<number> {
  return (await getQueue()).length;
}

export async function antre(item: QueueItem): Promise<void> {
  const list = await readQueue();
  if (list.some((x) => x.clientId === item.clientId)) return;
  await save([...list, { ...item, owner: owner ?? undefined }]);
}

export async function removeFromQueue(clientId: string): Promise<void> {
  await save((await readQueue()).filter((x) => x.clientId !== clientId));
}

export function listenToQueue(p: Listener): () => void {
  listeners.add(p);
  void getQueueCount().then(p);
  return () => {
    listeners.delete(p);
  };
}

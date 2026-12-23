// Uji asap, bukan uji beban: 5 pengguna 30 detik ke halaman publik.
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 5,
  duration: "30s",
  thresholds: { checks: ["rate>0.99"], http_req_duration: ["p(95)<2000"] },
};

export default function () {
  for (const path of ["/api/method/ping", "/login"]) {
    check(http.get(__ENV.BASE + path), { "200": (r) => r.status === 200 });
  }
  sleep(1);
}

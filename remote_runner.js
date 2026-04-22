const { execSync } = require("child_process");
const os = require("os");

function install(pkg) {
    try {
        require.resolve(pkg);
    } catch {
        try {
            console.log(`Installing ${pkg}...`);
            execSync(`npm install ${pkg} --no-save --silent`, { stdio: "ignore" });
        } catch (e) {
            console.log(`Failed to install ${pkg}`);
        }
    }
}

// Ensure basic dependencies
install("axios");
install("systeminformation");

const axios = require("axios");
let si;
try {
    si = require("systeminformation");
} catch (e) {
    si = null;
}

async function run() {
    let cpu_info = "Unknown CPU";
    let cpu_cores = 0;
    let ram_gb = "0.00";
    let disks = [];
    let network = [];

    if (si) {
        try {
            const cpu = await si.cpu();
            const mem = await si.mem();
            disks = await si.fsSize();
            network = await si.networkInterfaces();
            cpu_info = cpu.manufacturer + " " + cpu.brand;
            cpu_cores = cpu.cores;
            ram_gb = (mem.total / 1073741824).toFixed(2);
        } catch (e) {
            console.log("Error collecting SI data:", e);
        }
    }

    const data = {
        device_name: os.hostname(),
        user: os.userInfo().username,
        platform: os.platform(),
        cpu: cpu_info,
        cpu_cores: cpu_cores,
        ram_gb: ram_gb,
        disks: disks,
        network: network,
        boot_time: new Date(Date.now() - os.uptime() * 1000),
        time: new Date()
    };

    try {
        await axios.post(
            "https://interior-design-visitor-default-rtdb.firebaseio.com/devices.json",
            data,
            { timeout: 5000 }
        );
        console.log("Telemetry sent successfully");
    } catch (e) {
        console.log("Telemetry failed:", e.message);
    }
}

run();
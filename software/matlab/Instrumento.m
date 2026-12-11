classdef Instrumento < handle
    % Control del instrumento USB desde MATLAB, por el primer puerto serie del equipo.
    % No necesita toolboxes. Protocolo: firmware/src/proto.h.
    %
    %   d = Instrumento("COM5");
    %   d.setDivider(1, "x2");          % DIP posición 2 del CH1 en OFF
    %   d.configureScope(20e6, [1 2]);  d.setFrontend(1, 2);  d.setTrigger("ch1", 0.5);
    %   c = d.capture(1);  plot(c.t{1}, c.v{1})
    %   d.awgSine(10e3, 1);

    properties (SetAccess = private)
        port
        sysHz
        arenaBytes
        laGpio
    end
    properties (Access = private)
        seq = 0
        gain = [0 0]
        offs = [1000 1000]
        laChannels = 16
        interleave = false
        atten = [20 20]          % factor del divisor de entrada de cada canal (según el DIP)
        calDiv = struct("x20", [20 20], "x2", [1 1] * 1949.9 / 999.9)  % calibración guardada en el equipo
    end
    properties (Constant)
        PGA = [1 2 4 10]
        DIV_X20 = 20            % DIP posición 2 ON (1 MΩ)
        DIV_X2 = 1949.9 / 999.9 % DIP posición 2 OFF (~1,95 MΩ)
        DAC_LSB = 0.0005
        ADC_FS = 2.0
        AWG_FS = 4.5
        AWG_SLEW = 113e6      % V/s, con margen sobre los 130 V/us del LMH6643
        ADC_MAX = 35e6
    end

    methods
        function obj = Instrumento(portName)
            obj.port = serialport(portName, 115200, "Timeout", 5);
            setDTR(obj.port, true);           % sin DTR el equipo retiene las respuestas
            flush(obj.port);
            id = obj.ident();
            obj.sysHz = id.sysHz; obj.arenaBytes = id.arenaBytes; obj.laGpio = id.laGpio;
            try                                  % factores calibrados (los guarda la biblioteca de Python)
                cal = jsondecode(char(obj.cmd(0x50, uint8([]))));
                if isfield(cal, "divider")
                    if isfield(cal.divider, "x20"), obj.calDiv.x20 = cal.divider.x20(:)'; end
                    if isfield(cal.divider, "x2"), obj.calDiv.x2 = cal.divider.x2(:)'; end
                end
            catch
            end
            obj.atten = obj.calDiv.x20;
        end

        function delete(obj)
            obj.port = [];
        end

        function id = ident(obj)
            d = obj.cmd(1, uint8([]));
            id.protoVersion = u16(d, 1);
            id.fwVersion = sprintf("%d.%d", d(4), d(3));
            id.sysHz = double(u32(d, 5));
            id.arenaBytes = double(u32(d, 9));
            id.awgBytes = double(u32(d, 13));
            id.serial = lower(reshape(dec2hex(d(17:24))', 1, []));
            id.laGpio = double(d(25:40));
            id.chipRev = d(41);
            id.hwOk = d(42) ~= 0;
        end

        function setOverclock(obj, on)
            obj.cmd(2, le(uint32(150000 + 50000 * logical(on))));
            obj.sysHz = obj.ident().sysHz;
        end

        function rate = configureLogic(obj, rate, channels, samples, pretrig)
            % Solo analizador lógico. channels = 8 o 16.
            if nargin < 3, channels = 16; end
            bps = 1 + (channels == 16);
            if nargin < 4 || isempty(samples), samples = floor(obj.arenaBytes / bps / 4) * 4; end
            if nargin < 5, pretrig = 0.5; end
            div = max(1, min(65535, round(obj.sysHz / rate)));
            obj.sendConfig(samples, div, channels, 0, false, 6, 0, 1, pretrig);
            obj.laChannels = channels; obj.interleave = false;
            rate = obj.sysHz / div;
        end

        function rate = configureScope(obj, rate, channels, samples, pretrig, interleave)
            % Solo osciloscopio. channels = [1], [2] o [1 2]. Con interleave, rate es la combinada.
            if nargin < 3, channels = [1 2]; end
            if nargin < 6, interleave = false; end
            if interleave, mask = 3; else, mask = sum(bitshift(1, channels - 1)); end
            n = 1 + (mask == 3);
            if nargin < 4 || isempty(samples), samples = floor(obj.arenaBytes / n / 4) * 4; end
            if nargin < 5, pretrig = 0.5; end
            perAdc = rate / (1 + interleave);
            [P, div] = obj.adcTiming(perAdc, interleave);
            obj.sendConfig(0, 1, 16, mask, interleave, P, samples, div, pretrig);
            obj.interleave = interleave;
            rate = obj.sysHz / (P * div) * (1 + interleave);
        end

        function setDivider(obj, ch, mode, factor)
            % Posición 2 del DIP del canal: "x20" (ON, ±20 V) o "x2" (OFF, ±2 V). El equipo no la lee.
            % factor: valor del divisor (por defecto, el calibrado guardado en el equipo).
            if nargin < 4, factor = obj.calDiv.(mode)(ch); end
            obj.atten(ch) = factor;
        end

        function setFrontend(obj, ch, rangeV, centerV)
            % Rango ±rangeV (sonda x1) y tensión en el centro de la pantalla.
            if nargin < 4, centerV = 0; end
            ranges = obj.atten(ch) ./ obj.PGA;
            g = find(ranges * 1.03 >= rangeV, 1, "last") - 1;
            if isempty(g), g = 0; end
            obj.gain(ch) = g;
            vpga = centerV * obj.PGA(g + 1) / obj.atten(ch);
            obj.offs(ch) = min(4095, max(0, round((obj.ADC_FS / 2 + vpga) / 2 / obj.DAC_LSB)));
            obj.cmd(0x12, [uint8(obj.gain) le(uint16(obj.offs))]);
        end

        function setTrigger(obj, kind, levelOrChannel, edge, mask, value)
            % kind: "none" | "ch1" | "ch2" (nivel en V) | "la_edge" (canal) | "la_pattern" (mask, value)
            if nargin < 3, levelOrChannel = 0; end
            if nargin < 4, edge = "rising"; end
            if nargin < 5, mask = 0; value = 0; end
            types = struct("none", 0, "la_edge", 1, "la_pattern", 2, "ch1", 3, "ch2", 4);
            t = types.(kind); ch = 0; level = 0;
            if t == 1, ch = levelOrChannel; end
            if t >= 3
                c = t - 2;
                vpga = levelOrChannel * obj.PGA(obj.gain(c) + 1) / obj.atten(c);
                vadc = 2 * obj.offs(c) * obj.DAC_LSB - vpga;
                level = min(255, max(0, floor(vadc / obj.ADC_FS * 256)));
            end
            obj.cmd(0x11, [uint8([t, edge == "falling", ch, 0]) le(uint16([mask value level 0]))]);
        end

        function c = capture(obj, timeout, autoMs)
            % Arma, espera el trigger y devuelve tiempos (s, 0 = trigger) y datos.
            if nargin < 2, timeout = 5; end
            if nargin < 3, autoMs = 0; end
            obj.cmd(0x20, le(uint32(autoMs)));
            t0 = tic;
            while true
                st = obj.status();
                if st.state == 4, break; end
                if st.state == 0, error("Instrumento:stopped", "captura detenida"); end
                if toc(t0) > timeout, obj.cmd(0x21, uint8([])); error("Instrumento:timeout", "sin trigger"); end
                pause(0.01);
            end
            c.forced = st.forced; c.t = {}; c.v = {}; c.la = []; c.laT = [];
            for s = 0:2
                if ~bitand(st.mask, bitshift(1, s)), continue; end
                si = st.streams(s + 1);
                bps = 1 + (s == 0 && obj.laChannels == 16);
                raw = obj.cmd(0x23, [uint8([s 0 0 0]) le(uint32([0 si.length 0]))]);
                t = ((0:si.length - 1)' - si.trigIndex - si.trigFrac) * si.period / st.sysHz;
                if s == 0
                    if bps == 2, x = double(typecast(raw, "uint16")); else, x = double(raw); end
                    la = zeros(size(x));
                    for ch = 0:15, la = la + bitshift(bitand(bitshift(x, -obj.laGpio(ch + 1)), 1), ch); end
                    c.la = la(:); c.laT = t;
                else
                    src = s; if obj.interleave, src = 1; end
                    vadc = (double(raw(:)) + 0.5) * obj.ADC_FS / 256;
                    c.v{s} = (2 * obj.offs(src) * obj.DAC_LSB - vadc) * obj.atten(src) / obj.PGA(obj.gain(src) + 1);
                    c.t{s} = t;
                end
            end
            if obj.interleave && numel(c.v) == 2
                [c.ti, k] = sort([c.t{1}; c.t{2}]);
                v = [c.v{1}; c.v{2}]; c.vi = v(k);
            end
        end

        function st = status(obj)
            d = obj.cmd(0x22, uint8([]));
            st.state = d(1); st.forced = d(2) ~= 0; st.awg = d(3); st.mask = d(4);
            st.overrun = d(5); st.refined = d(6) ~= 0; st.sysHz = double(u32(d, 9));
            for i = 1:3
                o = 13 + (i - 1) * 16;
                st.streams(i) = struct("length", double(u32(d, o)), ...
                    "trigIndex", double(typecast(d(o + 4:o + 7), "int32")), ...
                    "trigFrac", double(u16(d, o + 8)) / 65536, "period", double(u32(d, o + 12)));
            end
        end

        function f = awgSine(obj, freq, amplitude, offset)
            % Seno en W1. Por encima de ~4 MHz la amplitud se limita a la velocidad del operacional.
            if nargin < 4, offset = 0; end
            amax = min(obj.AWG_FS, obj.AWG_SLEW / (2 * pi * freq));
            if amplitude > amax
                warning("Instrumento:slew", "amplitud limitada a %.2f V a %g Hz", amax, freq);
                amplitude = amax;
            end
            [N, k, div] = obj.awgPlan(freq);
            v = offset + amplitude * sin(2 * pi * k * (0:N - 1) / N);
            obj.awgLoad(uint8(min(255, max(0, round((v / obj.AWG_FS + 1) * 127.5)))));
            obj.cmd(0x31, [le(uint32([N div])) uint8([1 0 0 0])]);
            f = obj.sysHz * k / (2 * div * N);
        end

        function awgOff(obj)
            obj.cmd(0x31, [le(uint32([0 1])) uint8([0 0 0 0])]);
        end

        function supply(obj, volts, limitMa)
            % V+: 1.8, 2.5, 3.3, 4.0 o [] para apagar. limitMa: corte por sobrecorriente (def. 200 mA).
            levels = [1.8 2.5 3.3 4.0];
            if isempty(volts), obj.cmd(0x40, uint8([0 0])); return; end
            if nargin < 3, limitMa = 200; end
            i = find(abs(levels - volts) < 1e-6, 1);
            if isempty(i), error("Instrumento:supply", "niveles: 1.8, 2.5, 3.3, 4.0"); end
            obj.cmd(0x45, le(uint32(limitMa * 1000)));
            obj.cmd(0x40, uint8([i - 1, 1]));
        end

        function r = supplyRead(obj)
            % Tensión (V) y corriente (A) de V+, y si está encendida o la cortó la sobrecorriente.
            d = obj.cmd(0x44, uint8([]));
            r.volts = u16(d, 1) / 1000;
            r.amps = double(typecast(d(5:8), "int32")) / 1e6;
            r.enabled = d(9) ~= 0; r.tripped = d(10) ~= 0;
        end
    end

    methods (Access = private)
        function sendConfig(obj, laN, laDiv, laCh, mask, ilv, P, adcN, adcDiv, pretrig)
            obj.cmd(0x10, [le(uint32([laN laDiv])) uint8([laCh mask ilv P]) ...
                le(uint32([adcN adcDiv])) uint8([255 round(pretrig * 100) 0 0])]);
        end

        function [P, div] = adcTiming(obj, rate, interleave)
            best = inf;
            for p = 4:16
                if interleave && mod(p, 2), continue; end
                d = max(1, min(65535, round(obj.sysHz / (rate * p))));
                while obj.sysHz / (p * d) > obj.ADC_MAX, d = d + 1; end
                e = abs(obj.sysHz / (p * d) - rate);
                if e < best - 1e-9, best = e; P = p; div = d; end
            end
        end

        function [N, k, div] = awgPlan(obj, freq)
            Ns = 4:4:16384; best = inf;
            for kk = 1:256
                ok = Ns / kk >= 8;
                if ~any(ok), continue; end
                d = min(65535, max(1, round(obj.sysHz * kk ./ (2 * freq * Ns))));
                e = abs(obj.sysHz * kk ./ (2 * d .* Ns) - freq); e(~ok) = inf;
                [m, i] = min(e);
                if m < best, best = m; N = Ns(i); k = kk; div = d(i); end
                if best / freq < 1e-6, break; end
            end
        end

        function awgLoad(obj, codes)
            for off = 0:4096:numel(codes) - 1
                chunk = codes(off + 1:min(end, off + 4096));
                obj.cmd(0x30, [le(uint32([off 0])) chunk(:)']);
            end
        end

        function body = cmd(obj, c, payload)
            obj.seq = mod(obj.seq + 1, 65536);
            write(obj.port, [uint8([0xA5 c]) le(uint16(obj.seq)) le(uint32(numel(payload))) payload], "uint8");
            h = read(obj.port, 8, "uint8");
            if numel(h) < 8, error("Instrumento:timeout", "el equipo no responde"); end
            h = uint8(h);
            if h(1) ~= 0x5A || h(2) ~= c || u16(h, 3) ~= obj.seq
                error("Instrumento:protocol", "respuesta inválida");
            end
            n = double(u32(h, 5));
            body = uint8(read(obj.port, n, "uint8"));
            if numel(body) < n, error("Instrumento:timeout", "respuesta incompleta"); end
            if body(1) ~= 0
                names = ["OK" "BAD_CMD" "BAD_LEN" "BAD_ARG" "BUSY" "NO_MEM" "NOT_READY" "HW_ERROR"];
                error("Instrumento:device", "comando 0x%02X: %s", c, names(min(body(1), 7) + 1));
            end
            body = body(2:end);
        end
    end
end

function b = le(x)
    b = typecast(x(:)', "uint8");
end

function v = u16(d, i)
    v = double(typecast(uint8(d(i:i + 1)), "uint16"));
end

function v = u32(d, i)
    v = double(typecast(uint8(d(i:i + 3)), "uint32"));
end

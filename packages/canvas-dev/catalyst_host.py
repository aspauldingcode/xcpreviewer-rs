"""Persistent local UIKit host with bounded, owned-process AX control activation."""
from pathlib import Path
import json,subprocess,threading,os,shutil,signal,secrets
from live_host import NativeHost

class CatalystHost(NativeHost):
    def __init__(self,executable,work,width,height,scale,activator):
        self.executable=Path(executable).resolve();self.activator=Path(activator).resolve()
        self.action_lock=threading.Lock();self.activation_sequence=0
        self.identity=secrets.token_hex(16);self.work=Path(work);self.work.mkdir(parents=True,exist_ok=True)
        self.lock=threading.Lock();self.sequence=0;self.buffer=b'';self.logs=[];self.closed=False;self.native_pid=None
        self.width,self.height,self.scale=width,height,scale
        self.stderr=None;streams=[];created=[];input_fd=output_fd=None
        try:
            # Never overwrite a previous owner's log or remove its existing FIFO.
            self.stderr=(self.work/'stderr.log').open('xb');streams.append(self.stderr)
            for name in ['commands.fifo','replies.fifo']:
                path=self.work/name;os.mkfifo(path);created.append(path)
            input_fd=os.open(self.work/'commands.fifo',os.O_RDWR|os.O_NONBLOCK)
            output_fd=os.open(self.work/'replies.fifo',os.O_RDWR|os.O_NONBLOCK)
            stdin=os.fdopen(input_fd,'wb',buffering=0);input_fd=None;streams.append(stdin)
            stdout=os.fdopen(output_fd,'rb',buffering=0);output_fd=None;streams.append(stdout)
            self.process=subprocess.Popen(['/usr/bin/open','-n','-W','--stdin',str(self.work/'commands.fifo'),'--stdout',str(self.work/'replies.fifo'),'--stderr',str(self.work/'native.log'),str(self.executable.parents[2]),'--args',str(width),str(height),str(scale),str(self.work)],stdout=subprocess.DEVNULL,stderr=self.stderr,start_new_session=True)
            self.process.stdin=stdin;self.process.stdout=stdout
        except BaseException:
            for stream in reversed(streams):stream.close()
            for fd in [input_fd,output_fd]:
                if fd is not None:os.close(fd)
            for path in reversed(created):path.unlink(missing_ok=True)
            raise

    def request(self,action,**values):
        with self.action_lock:
            events=[]
            if action=='click':
                geometry,_=super().request('capture')
                self.native_pid=geometry['native_pid']
                error=self.exit_error()
                if error:raise RuntimeError(error)
                args=[str(self.activator),str(self.native_pid),str(self.executable),str(values['x']),str(values['y']),str(geometry['window_width']),str(geometry['window_height'])]
                result=subprocess.run(args,capture_output=True,timeout=4)
                if result.returncode:raise ValueError(result.stderr.decode(errors='replace')[-2000:] or 'Native activation failed')
                response=json.loads(result.stdout)
                if response.get('ok') is not True or response.get('action')!='AXPress':raise ValueError('Native activation receipt mismatch')
                events=['AXPress']
                self.activation_sequence+=1
            elif action!='capture':raise ValueError('Unsupported Catalyst action')
            receipt,data=super().request('capture')
            self.native_pid=receipt.get('native_pid',self.native_pid)
            receipt.update(events=events,event_sequence=self.activation_sequence)
            return receipt,data

    def close(self):
        with self.action_lock,self.lock:
            if self.closed:return
            self.closed=True
            try:self.process.stdin.close()
            except BrokenPipeError:pass
            try:self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pid=self.native_pid
                if pid is None:
                    try:pid=int((self.work/'host.pid').read_text())
                    except (OSError,ValueError):pid=None
                # The app is launched by LaunchServices, outside the open helper's process group.
                # Escalate only after an exact executable-path check of this owned process.
                if pid and pid>0:
                    command=subprocess.run(['/bin/ps','-p',str(pid),'-o','comm='],capture_output=True,text=True,timeout=2)
                    if command.stdout.strip()==str(self.executable):
                        try:os.kill(pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                if self.process.poll() is None:
                    try:self.process.wait(timeout=2)
                    except subprocess.TimeoutExpired:os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=2)
            self.process.stdout.close();self.stderr.close()
        shutil.rmtree(self.work,ignore_errors=True)

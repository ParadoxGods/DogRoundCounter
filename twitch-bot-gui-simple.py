import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import asyncio
from datetime import datetime
import queue
from twitchio.ext import commands

class MonkeyRoundTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("JCWRS Monkey Round Tracker")
        self.root.geometry("500x600")
        
        # Variables
        self.oauth_token = tk.StringVar()
        self.last_round = tk.StringVar(value="34")
        self.bot = None
        self.message_queue = queue.Queue()
        self.response_queue = queue.Queue()
        self.connected = False
        
        # Track the next possible rounds
        self.next_round_1 = None
        self.next_round_2 = None
        
        self.setup_gui()
        
    def setup_gui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Token Section
        token_frame = ttk.LabelFrame(main_frame, text="Connection", padding="10")
        token_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(token_frame, text="OAuth Token:").grid(row=0, column=0, sticky=tk.W)
        token_entry = ttk.Entry(token_frame, textvariable=self.oauth_token, width=35, show="*")
        token_entry.grid(row=0, column=1, padx=5)
        self.connect_btn = ttk.Button(token_frame, text="Connect", command=self.connect_bot)
        self.connect_btn.grid(row=0, column=2, padx=5)
        
        # Connection status
        self.connection_status = ttk.Label(token_frame, text="● Not Connected", foreground="red")
        self.connection_status.grid(row=1, column=0, columnspan=3, pady=5)
        
        # Round Tracking Section
        round_frame = ttk.LabelFrame(main_frame, text="Monkey Round Tracking", padding="10")
        round_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # Last round input
        input_frame = ttk.Frame(round_frame)
        input_frame.grid(row=0, column=0, pady=5)
        
        ttk.Label(input_frame, text="Last Monkey Round:").grid(row=0, column=0, sticky=tk.W)
        self.round_entry = ttk.Entry(input_frame, textvariable=self.last_round, width=10, font=("Arial", 14))
        self.round_entry.grid(row=0, column=1, padx=10)
        self.round_entry.bind("<Return>", lambda e: self.update_round())
        
        self.update_btn = ttk.Button(input_frame, text="Update Round", command=self.update_round)
        self.update_btn.grid(row=0, column=2, padx=5)
        self.update_btn.config(state="disabled")
        
        # Next round selection
        next_frame = ttk.LabelFrame(round_frame, text="Select Next Round", padding="10")
        next_frame.grid(row=1, column=0, pady=10, sticky=(tk.W, tk.E))
        
        self.next_label = ttk.Label(next_frame, text="Enter a round number above first", 
                                   font=("Arial", 10), foreground="gray")
        self.next_label.grid(row=0, column=0, columnspan=2, pady=5)
        
        # Buttons for next rounds (initially hidden)
        button_frame = ttk.Frame(next_frame)
        button_frame.grid(row=1, column=0, columnspan=2)
        
        self.round1_btn = ttk.Button(button_frame, text="", command=lambda: self.select_next_round(1),
                                    width=15, state="disabled")
        self.round1_btn.grid(row=0, column=0, padx=10, pady=5)
        
        self.round2_btn = ttk.Button(button_frame, text="", command=lambda: self.select_next_round(2),
                                    width=15, state="disabled")
        self.round2_btn.grid(row=0, column=1, padx=10, pady=5)
        
        # Command history
        self.command_label = ttk.Label(round_frame, text="Last command: None", 
                                      font=("Arial", 9), foreground="blue")
        self.command_label.grid(row=2, column=0, pady=5)
        
        # Quick Commands Section
        quick_frame = ttk.LabelFrame(main_frame, text="Quick Commands", padding="10")
        quick_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=5)
        
        # Timer buttons
        timer_frame = ttk.Frame(quick_frame)
        timer_frame.grid(row=0, column=0)
        
        ttk.Button(timer_frame, text="Timer 5m", 
                  command=lambda: self.send_command("!timer 5m")).grid(row=0, column=0, padx=5)
        ttk.Button(timer_frame, text="Timer 10m", 
                  command=lambda: self.send_command("!timer 10m")).grid(row=0, column=1, padx=5)
        ttk.Button(timer_frame, text="End Timer", 
                  command=lambda: self.send_command("!endtimer")).grid(row=0, column=2, padx=5)
        
        # Chat Log Section
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.chat_log = scrolledtext.ScrolledText(log_frame, height=12, width=50)
        self.chat_log.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
    def log_message(self, message, color=None):
        """Add message to chat log with optional color"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_log.insert(tk.END, f"[{timestamp}] {message}\n")
        if color:
            # Add color tag to the last line
            line_start = self.chat_log.index("end-2c linestart")
            line_end = self.chat_log.index("end-1c")
            self.chat_log.tag_add(color, line_start, line_end)
            self.chat_log.tag_config(color, foreground=color)
        self.chat_log.see(tk.END)
        
    def connect_bot(self):
        """Connect to Twitch with the provided token"""
        token = self.oauth_token.get()
        if not token:
            messagebox.showerror("Error", "Please enter an OAuth token\nGet one from: https://twitchapps.com/tmi/")
            return
            
        if not token.startswith("oauth:"):
            token = f"oauth:{token}"
            
        self.connect_btn.config(state="disabled", text="Connecting...")
        
        # Start bot in separate thread
        self.bot_thread = threading.Thread(target=self.run_bot, args=(token,))
        self.bot_thread.daemon = True
        self.bot_thread.start()
        
        # Check connection after a delay
        self.root.after(2000, self.check_connection)
        
    def check_connection(self):
        """Check if bot connected successfully"""
        if self.connected:
            self.connection_status.config(text="● Connected", foreground="green")
            self.connect_btn.config(text="Connected", state="disabled")
            self.update_btn.config(state="normal")
            self.log_message("Successfully connected to JCWRS channel", "green")
            
            # Enable round buttons if we have values
            if self.next_round_1 and self.next_round_2:
                self.round1_btn.config(state="normal")
                self.round2_btn.config(state="normal")
        else:
            self.connection_status.config(text="● Connection Failed", foreground="red")
            self.connect_btn.config(text="Connect", state="normal")
            self.log_message("Failed to connect. Check your token.", "red")
            
    def run_bot(self, token):
        """Run the bot in a separate thread"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            self.bot = SimpleBot(token, self.message_queue, self.response_queue, self)
            loop.run_until_complete(self.bot.start())
        except Exception as e:
            print(f"Bot error: {e}")
            self.connected = False
            
    def update_round(self):
        """Update the monkey round command"""
        if not self.connected:
            messagebox.showerror("Error", "Not connected to Twitch")
            return
            
        try:
            last = int(self.last_round.get())
            self.next_round_1 = last + 4
            self.next_round_2 = last + 5
            
            # Send the command
            command = f"!editcom !dogs {self.next_round_1} {self.next_round_2}"
            self.send_command(command)
            
            # Update UI
            self.command_label.config(text=f"Last command: {command}")
            self.next_label.config(text=f"dogs will spawn at round {self.next_round_1} or {self.next_round_2}")
            
            # Update button labels and enable them
            self.round1_btn.config(text=f"Round {self.next_round_1}", state="normal")
            self.round2_btn.config(text=f"Round {self.next_round_2}", state="normal")
            
            self.log_message(f"Updated dogs: {self.next_round_1} or {self.next_round_2}", "blue")
            
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid round number")
            
    def select_next_round(self, option):
        """Select which round the dogs actually spawned"""
        if option == 1:
            selected = self.next_round_1
        else:
            selected = self.next_round_2
            
        self.last_round.set(str(selected))
        self.log_message(f"dogs spawned at round {selected}", "green")
        
        # Automatically update for the next spawn
        self.update_round()
        
    def send_command(self, command):
        """Send command to Twitch chat"""
        if self.bot and self.connected:
            self.message_queue.put(command)
            self.log_message(f"→ {command}", "blue")
        else:
            messagebox.showerror("Error", "Bot not connected")
            
    def check_queues(self):
        """Check for messages from bot"""
        try:
            # Check response queue for chat messages
            while True:
                message = self.response_queue.get_nowait()
                # Only log relevant messages (not all chat)
                if any(keyword in message.lower() for keyword in ["monkey", "!editcom", "round"]):
                    self.log_message(f"Chat: {message}")
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.check_queues)


class SimpleBot(commands.Bot):
    """Simple bot for sending commands"""
    def __init__(self, token, message_queue, response_queue, gui):
        super().__init__(token=token, prefix='!', initial_channels=['jcwrs'])
        self.message_queue = message_queue
        self.response_queue = response_queue
        self.gui = gui
        
    async def event_ready(self):
        print(f'Bot ready | {self.nick}')
        self.gui.connected = True
        asyncio.create_task(self.check_queue())
        
    async def event_message(self, message):
        # Only log messages that might be relevant
        if not message.echo and any(keyword in message.content.lower() for keyword in ["monkey", "round", "!dogs"]):
            self.response_queue.put(f"{message.author.name}: {message.content}")
        await self.handle_commands(message)
        
    async def check_queue(self):
        """Check message queue and send messages"""
        while True:
            try:
                if not self.message_queue.empty():
                    message = self.message_queue.get()
                    channel = self.get_channel('jcwrs')
                    if channel:
                        await channel.send(message)
                        await asyncio.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"Error sending message: {e}")
            await asyncio.sleep(0.5)


if __name__ == "__main__":
    root = tk.Tk()
    app = MonkeyRoundTracker(root)
    app.check_queues()
    root.mainloop()

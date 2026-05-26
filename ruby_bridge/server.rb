# ruby_bridge - Sinatra HTTP bridge
require "sinatra"
require "json"

set :port, 18087
set :bind, "0.0.0.0"

$events = []
$mutex = Mutex.new

get "/health" do
  content_type :json
  { status: "ok" }.to_json
end

get "/bot-info" do
  content_type :json
  { botId: "ruby-bot", botName: "Ruby Bridge Bot", platform: "ruby" }.to_json
end

post "/ingest" do
  content_type :json
  body = JSON.parse(request.body.read)
  body["timestamp"] ||= Time.now.to_f
  $mutex.synchronize { $events << body }
  { ok: true, queued: $events.size }.to_json
end

get "/poll" do
  content_type :json
  timeout_ms = (params["timeoutMs"] || 1000).to_i
  max = [[1, (params["max"] || 20).to_i].max, 200].min

  deadline = Time.now + timeout_ms / 1000.0
  while $mutex.synchronize { $events.empty? } && Time.now < deadline
    sleep 0.1
  end

  batch = $mutex.synchronize { $events.shift(max) }
  { events: batch || [] }.to_json
end

post "/send" do
  content_type :json
  req = JSON.parse(request.body.read)
  puts "Outbound message => #{req}"
  { ok: true }.to_json
end

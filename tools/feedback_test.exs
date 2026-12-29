[compiler, _, _] = System.argv()
Code.require_file("ops/hosts/browser_loopback.exs", compiler)
ExUnit.start()
Mix.start()
:ok = Application.load(:ternlo)

defmodule WebFeedbackTest do
  use ExUnit.Case
  alias Ternlo.{BrowserLoopback, Feedback}
  @ip {127, 0, 0, 1}
  @host "Host: 127.0.0.1\r\n"
  @fields [
    {"origin", "https://example.test"},
    {"cookie", "session=member-a"},
    {"content-type", "application/x-www-form-urlencoded"}
  ]
  @form "csrf=proof-a&message=Good+morning"
  @modes %{
    "early" => :before_dispatch,
    "cancel" => :before_commit,
    "expiry" => :before_commit,
    "disconnect" => :after_commit,
    "late" => :after_commit
  }

  test "Web modules on the synthetic board" do
    [_, dir, scenario] = System.argv()
    digest = File.read!(Path.join(dir, "ternlo.approved")) |> String.trim()
    selection = {"browser-feedback-web-v1", digest}
    {:ok, gate} = Feedback.start_link(dir, selection, :synthetic_board, self())
    ref = make_ref()
    mode = Map.get(@modes, scenario, :run)
    {:ok, _} = BrowserLoopback.start_feedback(ref, 0, gate, self(), mode)
    on_exit(fn -> BrowserLoopback.stop(ref) end)
    {@ip, port} = :ranch.get_addr(ref)
    exercise(scenario, gate, port)
    refute_received {:dispatch, _}
    refute_received {:committed, _}
  end

  defp get(path \\ "/greeting", extra \\ ""),
    do: "GET #{path} HTTP/1.1\r\n" <> @host <> extra <> "\r\n"

  defp headers(n) do
    @host <>
      Enum.map_join(@fields, fn {k, v} -> "#{k}: #{v}\r\n" end) <>
      "Content-Length: #{n}\r\n\r\n"
  end

  defp post(body \\ @form), do: "POST /feedback HTTP/1.1\r\n" <> headers(byte_size(body)) <> body

  defp lookup(gate, body \\ @form) do
    n = byte_size(body)

    Feedback.lookup(gate, %{
      method: "POST",
      path: "/feedback",
      query: nil,
      body: body,
      selected: @fields,
      declared: n,
      header_bytes: byte_size(headers(n))
    })
  end

  defp send_wire(port, wire) do
    {:ok, socket} = :gen_tcp.connect(@ip, port, [:binary, active: false], 1000)
    :ok = :gen_tcp.send(socket, wire)
    socket
  end

  defp read(socket, acc \\ "") do
    case :gen_tcp.recv(socket, 0, 3000) do
      {:ok, data} -> read(socket, acc <> data)
      {:error, reason} when reason in [:closed, :econnreset] -> acc
    end
  end

  defp calls(n) do
    if n == 1 do
      assert_receive {:dispatch, pid}, 500
      refute Process.alive?(pid)
    end

    refute_received {:dispatch, _}
  end

  defp check(socket, code, count) do
    assert_receive {:reserved, id, serial, _, conn}, 500
    data = read(socket)
    assert_receive {:released, ^id, _}, 500
    refute Process.alive?(conn)
    calls(count)
    refute String.contains?(data, ["private-marker", "proof-a", "member-a", "Good+morning"])
    [head, body] = :binary.split(data, "\r\n\r\n")
    [status | fields] = String.split(head, "\r\n")
    assert String.starts_with?(status, "HTTP/1.1 #{code} ")
    assert serial > 0
    assert length(fields) == length(Enum.uniq_by(fields, &hd(String.split(&1, ":", parts: 2))))
    assert "x-request-id: req-#{serial}" in fields
    assert "cache-control: private, no-store" in fields
    assert "x-content-type-options: nosniff" in fields

    assert "content-security-policy: default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'" in fields

    assert "content-length: #{byte_size(body)}" in fields
    locations = Enum.filter(fields, &String.starts_with?(&1, "location:"))
    assert locations == if(code == 303, do: ["location: /greeting"], else: [])
    if code != 303, do: assert("content-type: text/plain; charset=utf-8" in fields)

    case code do
      200 -> assert body == "Hello, visitor"
      303 -> assert body == ""
      _ when count == 0 -> assert body == "Request failed"
      _ -> assert body == "Request could not be completed. Reference: req-#{serial}"
    end

    if code == 405, do: assert("allow: POST" in fields)
    serial
  end

  defp exercise("wire", gate, port) do
    padding = String.duplicate("x", 8192 - byte_size(@host) - 7)
    target = "/greeting?" <> String.duplicate("a", 246)

    for {wire, code} <- [
          {get(target <> "b"), 414},
          {get("/", "X: " <> padding <> "x\r\n"), 431},
          {get("/", @host), 400},
          {get("/", " x: private-marker\r\n"), 400},
          {String.replace(post(), "Length: 33", "Length: 1025"), 413}
        ],
        do: check(send_wire(port, wire), code, 0)

    for {wire, code} <- [
          {get(target, "X: " <> padding <> "\r\n"), 200},
          {get("/feedback"), 405},
          {get("/private-marker"), 404},
          {post(String.duplicate("x", 1024)), 403},
          {String.replace(post(), "member-a", "member-b"), 403},
          {String.replace(post(), "proof-a", "proof-b"), 403},
          {String.replace(post(), "example.test", "private-marker.test"), 403},
          {post("csrf=proof-a&message=%ZZprivate-marker"), 400},
          {post("csrf=proof-a&message="), 422}
        ],
        do: check(send_wire(port, wire), code, 1)

    assert %{attempts: 0, board: []} = Feedback.snapshot(gate)
  end

  defp exercise("save", gate, port) do
    first = check(send_wire(port, get("/greeting", "X-Request-Id: private-marker\r\n")), 200, 1)
    assert %{attempts: 0, board: []} = Feedback.snapshot(gate)
    socket = send_wire(port, "POST /feedback HTTP/1.1\r\n" <> headers(byte_size(@form)))
    refute_receive {:dispatch, _}, 50
    :ok = :gen_tcp.send(socket, @form)
    second = check(socket, 303, 1)
    assert first != second
    assert_receive {:committed, _}, 500
    assert %{attempts: 1, board: ["Good morning"]} = Feedback.snapshot(gate)
    check(send_wire(port, get()), 200, 1)
    check(send_wire(port, post(String.replace(@form, "+", "%20"))), 303, 1)
    assert %{attempts: 1, board: ["Good morning"]} = Feedback.snapshot(gate)
  end

  defp exercise("partial", gate, port) do
    socket = send_wire(port, String.replace_suffix(post(), "morning", ""))
    assert_receive {:reserved, id, _, until, conn}, 500
    queued = send_wire(port, get())
    refute_receive {:reserved, _, _, _, _}, 100
    assert read(socket) == ""
    assert_receive {:released, ^id, :silent}, 500
    assert (System.monotonic_time(:millisecond) - until) in -50..400
    refute Process.alive?(conn)
    check(queued, 200, 1)
    assert %{attempts: 0, board: []} = Feedback.snapshot(gate)
  end

  defp exercise(scenario, gate, port) do
    socket = send_wire(port, post())
    assert_receive {:reserved, id, _, until, conn}, 500
    committed = scenario in ["disconnect", "late"]

    if committed do
      assert_receive {:committed, ^id}, 500
    else
      assert_receive {:ready, ^id, worker}, 500
      Process.monitor(worker)
    end

    assert {:error, :timeout} = :gen_tcp.recv(socket, 0, 40)

    if scenario in ["expiry", "late"] do
      assert read(socket) == ""
      assert (System.monotonic_time(:millisecond) - until) in -50..400
    else
      :ok = :gen_tcp.close(socket)
    end

    assert_receive {:released, ^id, :silent}, 500
    refute Process.alive?(conn)
    unless committed, do: assert_receive({:DOWN, _, :process, _, _}, 500)
    calls(if scenario == "early", do: 0, else: 1)

    expected =
      cond do
        committed -> :committed
        scenario == "early" -> :unused
        true -> :cancelled
      end

    assert lookup(gate) == expected
    assert lookup(gate, "private-marker") == :denied
    next = send_wire(port, get())

    if scenario == "early" do
      assert_receive {:ready, _, reader}, 500
      send(reader, :continue)
    end

    check(next, 200, 1)
    snapshot = Feedback.snapshot(gate)
    assert snapshot.attempts == if(scenario == "early", do: 0, else: 1)
    assert snapshot.board == if(committed, do: ["Good morning"], else: [])
    Feedback.revoke(gate)
    assert lookup(gate) == :denied
  end
end

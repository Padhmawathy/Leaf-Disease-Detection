<?php

$conn = new mysqli("localhost","esskay012024_prasath","Solutions@12345.","esskay012024_data");


if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

$disease = $conn->real_escape_string($_GET['disease']);
$status = $conn->real_escape_string($_GET['status']);
$confidence = $conn->real_escape_string($_GET['confidence']);

$sql = "INSERT INTO plant_disease (disease_name,status,confidence)
        VALUES ('$disease','$status','$confidence')";

if ($conn->query($sql) === TRUE) {
    echo "Data Inserted";
} else {
    echo "Error: " . $conn->error;
}

$conn->close();
?>